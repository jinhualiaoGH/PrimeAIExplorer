from __future__ import annotations

from typing import Iterable

from kernel.exceptions import ValidationError

from .discovery_engine import BehavioralDiscoveryReport
from .hypothesis_contracts import (
    EvidencePolarity,
    EvidenceRecord,
    HypothesisKind,
    ScientificHypothesis,
)
from .identity import sha256_json
from .inference_engine import InferenceReport
from .ranking_engine import BehavioralRankingReport


def hypotheses_from_discovery(
    discovery: BehavioralDiscoveryReport,
) -> tuple[ScientificHypothesis, ...]:
    if not isinstance(discovery, BehavioralDiscoveryReport):
        raise ValidationError(
            "discovery must be BehavioralDiscoveryReport."
        )

    hypotheses: list[ScientificHypothesis] = []

    for anomaly in discovery.anomalies:
        if not anomaly.anomalous:
            continue

        seed = {
            "kind": "anomaly",
            "target_id": anomaly.target_id,
            "discovery_sha256": discovery.report_sha256,
        }

        hypotheses.append(
            ScientificHypothesis(
                hypothesis_id=(
                    "HYP-ANOM-"
                    + sha256_json(seed)[:16].upper()
                ),
                kind=HypothesisKind.ANOMALY,
                statement=(
                    f"Target {anomaly.target_id} exhibits behavior "
                    "that is structurally anomalous relative to the "
                    "comparison cohort."
                ),
                subject_ids=(anomaly.target_id,),
                metadata={
                    "anomaly_z_score": anomaly.z_score,
                    "distance_to_centroid":
                        anomaly.distance_to_centroid,
                },
            )
        )

    for cluster in discovery.clusters:
        if len(cluster.target_ids) < 2:
            continue

        seed = {
            "kind": "cluster",
            "targets": list(cluster.target_ids),
            "discovery_sha256": discovery.report_sha256,
        }

        hypotheses.append(
            ScientificHypothesis(
                hypothesis_id=(
                    "HYP-CLUSTER-"
                    + sha256_json(seed)[:16].upper()
                ),
                kind=HypothesisKind.CLUSTER,
                statement=(
                    "Targets "
                    + ", ".join(cluster.target_ids)
                    + " form a recurring behavioral similarity group."
                ),
                subject_ids=cluster.target_ids,
                metadata={
                    "cluster_id": cluster.cluster_id,
                },
            )
        )

    for transition in discovery.regime_transitions:
        if not transition.triggered:
            continue

        seed = {
            "kind": "regime",
            "axis_id": transition.axis_id,
            "left": transition.left_value,
            "right": transition.right_value,
            "discovery_sha256": discovery.report_sha256,
        }

        hypotheses.append(
            ScientificHypothesis(
                hypothesis_id=(
                    "HYP-REGIME-"
                    + sha256_json(seed)[:16].upper()
                ),
                kind=HypothesisKind.REGIME,
                statement=(
                    f"Behavioral regime changes between "
                    f"{transition.axis_id}={transition.left_value} and "
                    f"{transition.axis_id}={transition.right_value}."
                ),
                subject_ids=tuple(
                    vector.target_id
                    for vector in discovery.feature_vectors
                ),
                metadata={
                    "axis_id": transition.axis_id,
                    "left_value": transition.left_value,
                    "right_value": transition.right_value,
                    "change_score": transition.change_score,
                },
            )
        )

    return tuple(
        sorted(
            hypotheses,
            key=lambda item: item.hypothesis_id,
        )
    )


def evidence_from_discovery(
    *,
    hypotheses: Iterable[ScientificHypothesis],
    discovery: BehavioralDiscoveryReport,
    ranking: BehavioralRankingReport,
    inference: InferenceReport | None = None,
) -> tuple[EvidenceRecord, ...]:
    hypotheses = tuple(hypotheses)

    if discovery.ranking_report_sha256 != ranking.report_sha256:
        raise ValidationError(
            "discovery/ranking provenance mismatch."
        )

    evidence: list[EvidenceRecord] = []

    anomaly_by_target = {
        item.target_id: item
        for item in discovery.anomalies
    }
    cluster_by_id = {
        item.cluster_id: item
        for item in discovery.clusters
    }

    for hypothesis in hypotheses:
        if hypothesis.kind == HypothesisKind.ANOMALY:
            target_id = hypothesis.subject_ids[0]
            anomaly = anomaly_by_target.get(target_id)
            if anomaly is None:
                raise ValidationError(
                    "anomaly hypothesis has no discovery anomaly record."
                )

            strength = min(
                1.0,
                max(0.0, anomaly.z_score / 3.0),
            )

            evidence.append(
                EvidenceRecord(
                    evidence_id=(
                        "EVD-J6-"
                        + sha256_json(
                            {
                                "hypothesis_id":
                                    hypothesis.hypothesis_id,
                                "type":
                                    "anomaly_score",
                            }
                        )[:16].upper()
                    ),
                    hypothesis_id=hypothesis.hypothesis_id,
                    source_layer="J6",
                    source_sha256=discovery.report_sha256,
                    evidence_type="anomaly_score",
                    polarity=(
                        EvidencePolarity.SUPPORTS
                        if anomaly.anomalous
                        else EvidencePolarity.CONTRADICTS
                    ),
                    strength=strength,
                    summary=(
                        f"Anomaly z-score for {target_id}: "
                        f"{anomaly.z_score:.6f}."
                    ),
                )
            )

        elif hypothesis.kind == HypothesisKind.CLUSTER:
            cluster_id = hypothesis.metadata.get("cluster_id")
            cluster = cluster_by_id.get(cluster_id)
            if cluster is None:
                raise ValidationError(
                    "cluster hypothesis has no discovery cluster."
                )

            strength = min(
                1.0,
                max(
                    0.0,
                    (len(cluster.target_ids) - 1) / 3.0,
                ),
            )

            evidence.append(
                EvidenceRecord(
                    evidence_id=(
                        "EVD-J6-"
                        + sha256_json(
                            {
                                "hypothesis_id":
                                    hypothesis.hypothesis_id,
                                "type":
                                    "cluster_membership",
                            }
                        )[:16].upper()
                    ),
                    hypothesis_id=hypothesis.hypothesis_id,
                    source_layer="J6",
                    source_sha256=discovery.report_sha256,
                    evidence_type="cluster_membership",
                    polarity=EvidencePolarity.SUPPORTS,
                    strength=strength,
                    summary=(
                        "Discovery cluster contains "
                        + ", ".join(cluster.target_ids)
                        + "."
                    ),
                )
            )

        elif hypothesis.kind == HypothesisKind.REGIME:
            axis_id = hypothesis.metadata.get("axis_id")
            left = hypothesis.metadata.get("left_value")
            right = hypothesis.metadata.get("right_value")

            transition = next(
                (
                    item
                    for item in discovery.regime_transitions
                    if item.axis_id == axis_id
                    and item.left_value == left
                    and item.right_value == right
                ),
                None,
            )

            if transition is None:
                raise ValidationError(
                    "regime hypothesis has no discovery transition."
                )

            strength = min(
                1.0,
                max(0.0, transition.change_score / 3.0),
            )

            evidence.append(
                EvidenceRecord(
                    evidence_id=(
                        "EVD-J6-"
                        + sha256_json(
                            {
                                "hypothesis_id":
                                    hypothesis.hypothesis_id,
                                "type":
                                    "regime_transition",
                            }
                        )[:16].upper()
                    ),
                    hypothesis_id=hypothesis.hypothesis_id,
                    source_layer="J6",
                    source_sha256=discovery.report_sha256,
                    evidence_type="regime_transition",
                    polarity=(
                        EvidencePolarity.SUPPORTS
                        if transition.triggered
                        else EvidencePolarity.CONTRADICTS
                    ),
                    strength=strength,
                    summary=(
                        f"Regime change score: "
                        f"{transition.change_score:.6f}."
                    ),
                )
            )

    return tuple(
        sorted(
            evidence,
            key=lambda item: item.evidence_id,
        )
    )
