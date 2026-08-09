from __future__ import annotations

from collections import defaultdict

from kernel.exceptions import ValidationError
from scientific_campaign.identity import sha256_json

from .contracts import (
    DiscoveryCandidateBatch,
    DiscoveryCandidateKind,
    DiscoveryScope,
    DiscoverySignal,
    DiscoverySourceRole,
    ScientificArtifactRef,
    ScientificDiscoveryCandidate,
)
from .extraction_contracts import (
    CandidateExtractionPolicy,
    CandidateExtractionRecord,
    CandidateExtractionResult,
    DiscoveryObservation,
    ObservationRelation,
)
from .extraction_validation import validate_extraction_inputs


_KIND_BY_RELATION = {
    ObservationRelation.ABOVE_EXPECTED:
        DiscoveryCandidateKind.PATTERN,
    ObservationRelation.BELOW_EXPECTED:
        DiscoveryCandidateKind.PATTERN,
    ObservationRelation.SHIFT:
        DiscoveryCandidateKind.REGIME,
    ObservationRelation.STABLE:
        DiscoveryCandidateKind.INVARIANT,
    ObservationRelation.DISCONTINUITY:
        DiscoveryCandidateKind.ANOMALY,
    ObservationRelation.ASSOCIATION:
        DiscoveryCandidateKind.RELATIONSHIP,
}


class ScientificDiscoveryCandidateExtractor:
    def extract(
        self,
        *,
        program_id: str,
        program_sha256: str,
        domain: str,
        source_artifacts: tuple[ScientificArtifactRef, ...],
        observations: tuple[DiscoveryObservation, ...],
        policy: CandidateExtractionPolicy | None = None,
        batch_id: str | None = None,
        extraction_id: str | None = None,
    ) -> tuple[
        DiscoveryCandidateBatch,
        CandidateExtractionResult,
    ]:
        if not isinstance(program_id, str) or not program_id.strip():
            raise ValidationError(
                "program_id must be a non-empty string."
            )
        if not isinstance(program_sha256, str):
            raise ValidationError(
                "program_sha256 must be a string."
            )
        if not isinstance(domain, str) or not domain.strip():
            raise ValidationError(
                "domain must be a non-empty string."
            )

        policy = (
            CandidateExtractionPolicy()
            if policy is None
            else policy
        )
        if not isinstance(policy, CandidateExtractionPolicy):
            raise ValidationError(
                "policy must be CandidateExtractionPolicy."
            )

        source_artifacts = tuple(source_artifacts)
        observations = tuple(observations)

        artifact_map = validate_extraction_inputs(
            source_artifacts=source_artifacts,
            observations=observations,
        )

        eligible = tuple(
            item
            for item in observations
            if (
                item.strength >= policy.minimum_strength
                and item.strength >= policy.minimum_salience
            )
        )

        if not eligible:
            raise ValidationError(
                "no observations satisfy the extraction policy."
            )

        groups: dict[
            tuple[str, ObservationRelation, str],
            list[DiscoveryObservation],
        ] = defaultdict(list)

        for item in eligible:
            if policy.merge_same_metric_relation:
                key = (
                    item.metric_id,
                    item.relation,
                    item.artifact_sha256,
                )
            else:
                key = (
                    item.observation_id,
                    item.relation,
                    item.artifact_sha256,
                )
            groups[key].append(item)

        candidates = []
        records = []

        for key in sorted(
            groups,
            key=lambda item: (
                item[0],
                item[1].value,
                item[2],
            ),
        ):
            group = tuple(
                sorted(
                    groups[key],
                    key=lambda item: item.observation_id,
                )
            )
            representative = group[0]
            source = artifact_map[representative.artifact_sha256]

            signals = tuple(
                DiscoverySignal(
                    signal_id=item.observation_id,
                    metric_id=item.metric_id,
                    value=item.value,
                    strength=item.strength,
                    description=item.description,
                )
                for item in group
            )

            mean_strength = (
                sum(item.strength for item in group)
                / len(group)
            )
            relation = representative.relation
            kind = _KIND_BY_RELATION[relation]

            metric_label = representative.metric_id.replace("_", " ")
            title = (
                f"{relation.value.replace('_', ' ')} "
                f"{metric_label}"
            )
            statement = (
                f"Observed {representative.metric_id} exhibits "
                f"{relation.value.replace('_', ' ')} behavior "
                f"within the extracted scientific domain."
            )

            candidate_seed = {
                "schema_version": "m2.0",
                "program_sha256": program_sha256.lower(),
                "domain": domain.strip(),
                "source_sha256": source.artifact_sha256,
                "relation": relation.value,
                "observation_sha256s": [
                    item.observation_sha256
                    for item in group
                ],
                "policy_sha256": policy.policy_sha256,
            }

            candidate_id = (
                "DISCOVERY-CANDIDATE-"
                + sha256_json(candidate_seed)[:20].upper()
            )

            candidate = ScientificDiscoveryCandidate(
                candidate_id=candidate_id,
                kind=kind,
                title=title,
                statement=statement,
                scope=DiscoveryScope(
                    domain=domain,
                    coordinates=(
                        ("metric_id", representative.metric_id),
                        ("relation", relation.value),
                    ),
                ),
                sources=(
                    ScientificArtifactRef(
                        artifact_type=source.artifact_type,
                        artifact_id=source.artifact_id,
                        artifact_sha256=source.artifact_sha256,
                        role=DiscoverySourceRole.PRIMARY,
                    ),
                ),
                signals=signals,
                salience=mean_strength,
                novelty=policy.default_novelty,
                reproducibility=policy.default_reproducibility,
                tags=(
                    kind.value,
                    representative.metric_id,
                    relation.value,
                ),
            )
            candidates.append(candidate)

            records.append(
                CandidateExtractionRecord(
                    observation_sha256s=tuple(
                        item.observation_sha256
                        for item in group
                    ),
                    candidate_sha256=candidate.candidate_sha256,
                )
            )

        resolved_batch_id = (
            batch_id.strip()
            if isinstance(batch_id, str) and batch_id.strip()
            else (
                "DISCOVERY-BATCH-"
                + sha256_json(
                    {
                        "schema_version": "m2.0",
                        "program_sha256": program_sha256.lower(),
                        "candidate_sha256s": sorted(
                            item.candidate_sha256
                            for item in candidates
                        ),
                    }
                )[:20].upper()
            )
        )

        batch = DiscoveryCandidateBatch(
            batch_id=resolved_batch_id,
            program_id=program_id,
            program_sha256=program_sha256,
            source_artifacts=source_artifacts,
            candidates=tuple(candidates),
        )

        resolved_extraction_id = (
            extraction_id.strip()
            if isinstance(extraction_id, str) and extraction_id.strip()
            else (
                "CANDIDATE-EXTRACTION-"
                + sha256_json(
                    {
                        "schema_version": "m2.0",
                        "program_sha256": program_sha256.lower(),
                        "policy_sha256": policy.policy_sha256,
                        "batch_sha256": batch.batch_sha256,
                    }
                )[:20].upper()
            )
        )

        result = CandidateExtractionResult(
            extraction_id=resolved_extraction_id,
            program_id=program_id,
            program_sha256=program_sha256,
            policy_sha256=policy.policy_sha256,
            source_artifact_sha256s=tuple(
                item.artifact_sha256
                for item in source_artifacts
            ),
            observation_sha256s=tuple(
                item.observation_sha256
                for item in observations
            ),
            records=tuple(records),
            candidate_batch_sha256=batch.batch_sha256,
        )

        return batch, result
