from __future__ import annotations

from dataclasses import replace
from hashlib import sha256
import json
from statistics import mean

from .scientific_federation_contracts import (
    FederatedInstitution,
    FederationAdaptationResult,
    FederationEvent,
    FederationEventKind,
    FederationMetrics,
    FederationPolicy,
    FederationState,
    InstitutionMembershipState,
    ScientificFederationRecord,
)


class ScientificFederationEngine:
    """
    Govern multiple scientific institutions as a federation.

    N16 coordinates strategy-bearing institutions under shared capacity.
    It does not establish scientific truth and does not execute experiments,
    campaigns, programs, missions, institutions, or external systems.
    """

    def register(
        self,
        *,
        federation_id: str,
        institution_memory_sha256: str,
        institutions: tuple[FederatedInstitution, ...],
        reason: str = "scientific federation registered",
    ) -> ScientificFederationRecord:
        if not federation_id or not federation_id.strip():
            raise ValueError("federation_id must be non-empty.")

        if not institution_memory_sha256 or not institution_memory_sha256.strip():
            raise ValueError(
                "institution_memory_sha256 must be non-empty."
            )

        if not institutions:
            raise ValueError(
                "scientific federation must contain at least one institution."
            )

        ordered = tuple(
            sorted(
                institutions,
                key=lambda item: item.institution_id,
            )
        )

        ids = [item.institution_id for item in ordered]

        if len(ids) != len(set(ids)):
            raise ValueError(
                "duplicate institution_id in scientific federation."
            )

        known = set(ids)

        for item in ordered:
            unknown_complements = (
                set(item.complementary_institution_ids) - known
            )
            unknown_conflicts = (
                set(item.conflicting_institution_ids) - known
            )

            if unknown_complements:
                raise ValueError(
                    f"unknown complementary institution(s) for "
                    f"{item.institution_id}: "
                    + ", ".join(sorted(unknown_complements))
                )

            if unknown_conflicts:
                raise ValueError(
                    f"unknown conflicting institution(s) for "
                    f"{item.institution_id}: "
                    + ", ".join(sorted(unknown_conflicts))
                )

        federation = ScientificFederationRecord(
            federation_id=federation_id,
            institution_memory_sha256=institution_memory_sha256,
            state=FederationState.PLANNED,
            institutions=ordered,
        )

        return self._append_event(
            federation,
            kind=FederationEventKind.REGISTERED,
            subject_id=federation_id,
            detail=reason,
        )

    def start(
        self,
        *,
        federation: ScientificFederationRecord,
        reason: str = "scientific federation started",
    ) -> ScientificFederationRecord:
        if federation.state is not FederationState.PLANNED:
            raise ValueError("only planned federation can start.")

        return self._append_event(
            replace(
                federation,
                state=FederationState.ACTIVE,
            ),
            kind=FederationEventKind.STARTED,
            subject_id=federation.federation_id,
            detail=reason,
        )

    def pause(
        self,
        *,
        federation: ScientificFederationRecord,
        policy: FederationPolicy | None = None,
        reason: str = "scientific federation paused",
    ) -> ScientificFederationRecord:
        policy = policy or FederationPolicy()

        if not policy.allow_pause_resume:
            raise ValueError("policy does not allow pause/resume.")

        if federation.state is not FederationState.ACTIVE:
            raise ValueError("only active federation can pause.")

        return self._append_event(
            replace(
                federation,
                state=FederationState.PAUSED,
            ),
            kind=FederationEventKind.PAUSED,
            subject_id=federation.federation_id,
            detail=reason,
        )

    def resume(
        self,
        *,
        federation: ScientificFederationRecord,
        policy: FederationPolicy | None = None,
        reason: str = "scientific federation resumed",
    ) -> ScientificFederationRecord:
        policy = policy or FederationPolicy()

        if not policy.allow_pause_resume:
            raise ValueError("policy does not allow pause/resume.")

        if federation.state is not FederationState.PAUSED:
            raise ValueError("only paused federation can resume.")

        return self._append_event(
            replace(
                federation,
                state=FederationState.ACTIVE,
            ),
            kind=FederationEventKind.RESUMED,
            subject_id=federation.federation_id,
            detail=reason,
        )

    @staticmethod
    def calculate_federation_score(
        *,
        strategic_alignment: float,
        diversity_value: float,
        evidence_maturity: float,
        coordination_value: float,
        resilience_value: float,
        estimated_allocation: float,
        policy: FederationPolicy | None = None,
    ) -> float:
        policy = policy or FederationPolicy()

        return (
            policy.strategic_alignment_weight * float(strategic_alignment)
            + policy.federation_diversity_weight * float(diversity_value)
            + policy.evidence_maturity_weight * float(evidence_maturity)
            + policy.coordination_value_weight * float(coordination_value)
            + policy.resilience_weight * float(resilience_value)
            - policy.cost_weight * float(estimated_allocation)
        )

    def adapt_portfolio(
        self,
        *,
        federation: ScientificFederationRecord,
        policy: FederationPolicy | None = None,
        reason: str = "federated institution portfolio adapted",
    ) -> FederationAdaptationResult:
        policy = policy or FederationPolicy()

        if federation.state not in {
            FederationState.PLANNED,
            FederationState.ACTIVE,
            FederationState.PAUSED,
        }:
            raise ValueError(
                "federation state does not allow portfolio adaptation."
            )

        scored: list[FederatedInstitution] = []

        for institution in federation.institutions:
            if institution.state is InstitutionMembershipState.RETIRED:
                scored.append(institution)
                continue

            score = self.calculate_federation_score(
                strategic_alignment=institution.strategic_alignment,
                diversity_value=institution.diversity_value,
                evidence_maturity=institution.evidence_maturity,
                coordination_value=institution.coordination_value,
                resilience_value=institution.resilience_value,
                estimated_allocation=institution.estimated_allocation,
                policy=policy,
            )

            scored.append(
                replace(
                    institution,
                    federation_score=score,
                )
            )

        eligible = [
            institution
            for institution in scored
            if institution.state is not InstitutionMembershipState.RETIRED
        ]

        ranked = sorted(
            eligible,
            key=lambda institution: (
                -float(institution.federation_score),
                institution.institution_id,
            ),
        )

        selected: list[str] = []
        allocation = 0.0
        institution_map = {
            item.institution_id: item
            for item in scored
        }

        for institution in ranked:
            if (
                policy.maximum_active_institutions is not None
                and len(selected) >= policy.maximum_active_institutions
            ):
                break

            candidate_allocation = (
                allocation + institution.estimated_allocation
            )

            if (
                policy.maximum_total_allocation is not None
                and candidate_allocation > policy.maximum_total_allocation
            ):
                continue

            if self._conflicts_with_selected(
                institution=institution,
                selected_ids=set(selected),
                institution_map=institution_map,
            ):
                continue

            selected.append(institution.institution_id)
            allocation = candidate_allocation

        if len(selected) < policy.minimum_active_institutions:
            raise ValueError(
                "federation adaptation cannot satisfy "
                "minimum_active_institutions."
            )

        selected_set = set(selected)
        deferred: list[str] = []
        updated: list[FederatedInstitution] = []

        for institution in scored:
            if institution.state is InstitutionMembershipState.RETIRED:
                updated.append(institution)
                continue

            if institution.institution_id in selected_set:
                updated.append(
                    replace(
                        institution,
                        state=InstitutionMembershipState.ACTIVE,
                    )
                )
            else:
                updated.append(
                    replace(
                        institution,
                        state=InstitutionMembershipState.DEFERRED,
                    )
                )
                deferred.append(institution.institution_id)

        updated_federation = replace(
            federation,
            institutions=tuple(
                sorted(
                    updated,
                    key=lambda item: item.institution_id,
                )
            ),
        )

        updated_federation = self._append_event(
            updated_federation,
            kind=FederationEventKind.PORTFOLIO_ADAPTED,
            subject_id=federation.federation_id,
            detail=(
                f"{reason}; active={','.join(sorted(selected))}; "
                f"allocation={allocation!r}"
            ),
        )

        return FederationAdaptationResult(
            federation=updated_federation,
            active_institution_ids=tuple(sorted(selected)),
            deferred_institution_ids=tuple(sorted(deferred)),
            metrics=self.metrics(updated_federation),
        )

    def change_membership_state(
        self,
        *,
        federation: ScientificFederationRecord,
        institution_id: str,
        to_state: InstitutionMembershipState,
        reason: str,
        policy: FederationPolicy | None = None,
    ) -> ScientificFederationRecord:
        policy = policy or FederationPolicy()

        institution = self._require_institution(
            federation,
            institution_id,
        )

        if (
            institution.state is InstitutionMembershipState.RETIRED
            and to_state is not InstitutionMembershipState.RETIRED
        ):
            raise ValueError("retired institution membership is terminal.")

        updated = replace(
            institution,
            state=to_state,
        )

        candidate = replace(
            federation,
            institutions=self._replace_institution(
                federation.institutions,
                updated,
            ),
        )

        active_count = sum(
            item.state is InstitutionMembershipState.ACTIVE
            for item in candidate.institutions
        )

        if (
            federation.state is FederationState.ACTIVE
            and active_count < policy.minimum_active_institutions
        ):
            raise ValueError(
                "operation would violate minimum_active_institutions."
            )

        return self._append_event(
            candidate,
            kind=FederationEventKind.MEMBERSHIP_CHANGED,
            subject_id=institution_id,
            detail=(
                f"{institution.state.value}->{to_state.value}: {reason}"
            ),
        )

    def complete(
        self,
        *,
        federation: ScientificFederationRecord,
        reason: str = "scientific federation completed",
    ) -> ScientificFederationRecord:
        if federation.state not in {
            FederationState.ACTIVE,
            FederationState.PAUSED,
        }:
            raise ValueError(
                "only active or paused federation can complete."
            )

        return self._append_event(
            replace(
                federation,
                state=FederationState.COMPLETED,
            ),
            kind=FederationEventKind.COMPLETED,
            subject_id=federation.federation_id,
            detail=reason,
        )

    def stop(
        self,
        *,
        federation: ScientificFederationRecord,
        reason: str,
    ) -> ScientificFederationRecord:
        if federation.state not in {
            FederationState.ACTIVE,
            FederationState.PAUSED,
        }:
            raise ValueError(
                "only active or paused federation can stop."
            )

        return self._append_event(
            replace(
                federation,
                state=FederationState.STOPPED,
            ),
            kind=FederationEventKind.STOPPED,
            subject_id=federation.federation_id,
            detail=reason,
        )

    def cancel(
        self,
        *,
        federation: ScientificFederationRecord,
        reason: str,
    ) -> ScientificFederationRecord:
        if federation.state in {
            FederationState.COMPLETED,
            FederationState.CANCELLED,
        }:
            raise ValueError(
                "completed/cancelled federation cannot be cancelled."
            )

        return self._append_event(
            replace(
                federation,
                state=FederationState.CANCELLED,
            ),
            kind=FederationEventKind.CANCELLED,
            subject_id=federation.federation_id,
            detail=reason,
        )

    def metrics(
        self,
        federation: ScientificFederationRecord,
    ) -> FederationMetrics:
        active = [
            institution
            for institution in federation.institutions
            if institution.state is InstitutionMembershipState.ACTIVE
        ]

        active_scores = [
            float(institution.federation_score)
            for institution in active
            if institution.federation_score is not None
        ]

        active_domains = {
            domain
            for institution in active
            for domain in institution.domains
        }

        return FederationMetrics(
            institution_count=len(federation.institutions),
            active_count=len(active),
            paused_count=sum(
                institution.state is InstitutionMembershipState.PAUSED
                for institution in federation.institutions
            ),
            deferred_count=sum(
                institution.state is InstitutionMembershipState.DEFERRED
                for institution in federation.institutions
            ),
            retired_count=sum(
                institution.state is InstitutionMembershipState.RETIRED
                for institution in federation.institutions
            ),
            active_total_allocation=sum(
                institution.estimated_allocation
                for institution in active
            ),
            active_domain_count=len(active_domains),
            mean_active_federation_score=(
                mean(active_scores)
                if active_scores
                else None
            ),
        )

    @staticmethod
    def _conflicts_with_selected(
        *,
        institution: FederatedInstitution,
        selected_ids: set[str],
        institution_map,
    ) -> bool:
        if set(institution.conflicting_institution_ids) & selected_ids:
            return True

        for selected_id in selected_ids:
            selected = institution_map[selected_id]

            if (
                institution.institution_id
                in selected.conflicting_institution_ids
            ):
                return True

        return False

    @staticmethod
    def _replace_institution(
        institutions: tuple[FederatedInstitution, ...],
        updated: FederatedInstitution,
    ) -> tuple[FederatedInstitution, ...]:
        return tuple(
            sorted(
                (
                    updated
                    if item.institution_id == updated.institution_id
                    else item
                    for item in institutions
                ),
                key=lambda item: item.institution_id,
            )
        )

    @staticmethod
    def _require_institution(
        federation: ScientificFederationRecord,
        institution_id: str,
    ) -> FederatedInstitution:
        try:
            return federation.institution_map()[institution_id]
        except KeyError as exc:
            raise KeyError(
                f"unknown institution: {institution_id}"
            ) from exc

    def _append_event(
        self,
        federation: ScientificFederationRecord,
        *,
        kind: FederationEventKind,
        subject_id: str,
        detail: str,
    ) -> ScientificFederationRecord:
        parent = (
            federation.events[-1].event_sha256
            if federation.events
            else None
        )

        event = FederationEvent.build(
            sequence=len(federation.events) + 1,
            kind=kind,
            subject_id=subject_id,
            detail=detail,
            parent_event_sha256=parent,
        )

        return self._seal(
            replace(
                federation,
                events=(*federation.events, event),
            )
        )

    @staticmethod
    def _seal(
        federation: ScientificFederationRecord,
    ) -> ScientificFederationRecord:
        payload = {
            "federation_id": federation.federation_id,
            "institution_memory_sha256": federation.institution_memory_sha256,
            "state": federation.state.value,
            "institutions": [
                {
                    "institution_id": institution.institution_id,
                    "objective": institution.objective,
                    "strategy_sha256": institution.strategy_sha256,
                    "state": institution.state.value,
                    "strategic_alignment": institution.strategic_alignment,
                    "diversity_value": institution.diversity_value,
                    "evidence_maturity": institution.evidence_maturity,
                    "coordination_value": institution.coordination_value,
                    "resilience_value": institution.resilience_value,
                    "estimated_allocation": institution.estimated_allocation,
                    "federation_score": institution.federation_score,
                    "domains": list(institution.domains),
                    "complementary_institution_ids": list(
                        institution.complementary_institution_ids
                    ),
                    "conflicting_institution_ids": list(
                        institution.conflicting_institution_ids
                    ),
                    "metadata": list(institution.metadata),
                }
                for institution in federation.institutions
            ],
            "events": [
                event.event_sha256
                for event in federation.events
            ],
        }

        digest = sha256(
            json.dumps(
                payload,
                sort_keys=True,
                separators=(",", ":"),
            ).encode("utf-8")
        ).hexdigest()

        return replace(
            federation,
            federation_sha256=digest,
        )
