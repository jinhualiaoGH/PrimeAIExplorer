from dataclasses import replace

import pytest

from comparative_science import (
    BehavioralDiscoveryEngine,
    BehavioralRankingEngine,
    CellMetricObservation,
    ComparativeStatisticsEngine,
    ComparativeStudyDefinition,
    DiscoveryPolicy,
    EvidencePolarity,
    EvidenceRecord,
    ExperimentalMatrixBuilder,
    HypothesisKind,
    HypothesisStatus,
    MetricDirection,
    ModelTargetRef,
    ReplicationPolicy,
    ScientificHypothesis,
    ScientificHypothesisEngine,
    StatisticalInferenceEngine,
    StudyAxis,
    StudyInputRef,
    StudyMetricSpec,
    assess_evidence,
    evidence_from_discovery,
    hypotheses_from_discovery,
)
from kernel.exceptions import ValidationError


def study():
    return ComparativeStudyDefinition(
        study_id="STUDY-J7",
        title="J7 hypothesis study",
        task_family="scientific_interpretation",
        targets=(
            ModelTargetRef("a", "p", "a"),
            ModelTargetRef("b", "p", "b"),
            ModelTargetRef("c", "p", "c"),
        ),
        inputs=(
            StudyInputRef("dataset", "1", "dataset"),
        ),
        metrics=(
            StudyMetricSpec(
                "accuracy",
                MetricDirection.HIGHER_IS_BETTER,
            ),
            StudyMetricSpec(
                "latency",
                MetricDirection.LOWER_IS_BETTER,
            ),
        ),
        axes=(
            StudyAxis(
                "window_size",
                (4, 8, 16),
                ordered=True,
            ),
        ),
        replication_policy=ReplicationPolicy(
            repetitions=2,
            minimum_successes=1,
        ),
    )


def observations(s, matrix):
    values = {
        ("a", 4, 1, "accuracy"): 0.80,
        ("a", 4, 2, "accuracy"): 0.82,
        ("a", 8, 1, "accuracy"): 0.83,
        ("a", 8, 2, "accuracy"): 0.85,
        ("a", 16, 1, "accuracy"): 0.96,
        ("a", 16, 2, "accuracy"): 0.98,

        ("b", 4, 1, "accuracy"): 0.79,
        ("b", 4, 2, "accuracy"): 0.81,
        ("b", 8, 1, "accuracy"): 0.82,
        ("b", 8, 2, "accuracy"): 0.84,
        ("b", 16, 1, "accuracy"): 0.94,
        ("b", 16, 2, "accuracy"): 0.96,

        ("c", 4, 1, "accuracy"): 0.60,
        ("c", 4, 2, "accuracy"): 0.62,
        ("c", 8, 1, "accuracy"): 0.61,
        ("c", 8, 2, "accuracy"): 0.63,
        ("c", 16, 1, "accuracy"): 0.62,
        ("c", 16, 2, "accuracy"): 0.64,

        ("a", 4, 1, "latency"): 2.00,
        ("a", 4, 2, "latency"): 2.10,
        ("a", 8, 1, "latency"): 2.10,
        ("a", 8, 2, "latency"): 2.20,
        ("a", 16, 1, "latency"): 3.20,
        ("a", 16, 2, "latency"): 3.30,

        ("b", 4, 1, "latency"): 1.90,
        ("b", 4, 2, "latency"): 2.00,
        ("b", 8, 1, "latency"): 2.00,
        ("b", 8, 2, "latency"): 2.10,
        ("b", 16, 1, "latency"): 3.00,
        ("b", 16, 2, "latency"): 3.10,

        ("c", 4, 1, "latency"): 0.90,
        ("c", 4, 2, "latency"): 1.00,
        ("c", 8, 1, "latency"): 0.95,
        ("c", 8, 2, "latency"): 1.05,
        ("c", 16, 1, "latency"): 1.00,
        ("c", 16, 2, "latency"): 1.10,
    }

    result = []

    for cell in matrix.cells:
        window = cell.coordinate.to_dict()["window_size"]

        for metric_id in ("accuracy", "latency"):
            result.append(
                CellMetricObservation(
                    observation_id=f"O-{cell.cell_id}-{metric_id}",
                    study_id=s.study_id,
                    study_sha256=s.study_sha256,
                    matrix_id=matrix.matrix_id,
                    matrix_sha256=matrix.matrix_sha256,
                    cell_id=cell.cell_id,
                    target_id=cell.target.target_id,
                    metric_id=metric_id,
                    value=values[
                        (
                            cell.target.target_id,
                            window,
                            cell.repetition,
                            metric_id,
                        )
                    ],
                    repetition=cell.repetition,
                    coordinate=cell.coordinate.to_dict(),
                )
            )

    return tuple(result)


def upstream():
    s = study()
    m = ExperimentalMatrixBuilder().build(s)
    obs = observations(s, m)

    stats = ComparativeStatisticsEngine().build_report(
        study=s,
        matrix=m,
        observations=obs,
    )

    inference = StatisticalInferenceEngine().build_report(
        study=s,
        matrix=m,
        observations=obs,
        bootstrap_resamples=200,
    )

    ranking = BehavioralRankingEngine().build_report(
        study=s,
        statistics_report=stats,
        inference_report=inference,
    )

    discovery = BehavioralDiscoveryEngine().build_report(
        study=s,
        matrix=m,
        observations=obs,
        statistics_report=stats,
        ranking_report=ranking,
        policy=DiscoveryPolicy(
            cluster_distance_threshold=1.5,
            anomaly_z_threshold=1.0,
            regime_change_threshold=0.8,
            primary_axis_id="window_size",
        ),
    )

    return s, m, obs, stats, inference, ranking, discovery


def test_hypothesis_contract():
    value = ScientificHypothesis(
        "H1",
        HypothesisKind.ANOMALY,
        "Target is anomalous.",
        ("a",),
    )
    assert value.kind == HypothesisKind.ANOMALY


def test_hypothesis_kind_string():
    value = ScientificHypothesis(
        "H1",
        "anomaly",
        "Target is anomalous.",
        ("a",),
    )
    assert value.kind == HypothesisKind.ANOMALY


def test_hypothesis_requires_subject():
    with pytest.raises(ValidationError):
        ScientificHypothesis(
            "H1",
            HypothesisKind.ANOMALY,
            "Target is anomalous.",
            (),
        )


def test_hypothesis_subject_order_normalized():
    a = ScientificHypothesis(
        "H1",
        HypothesisKind.CLUSTER,
        "Cluster.",
        ("b", "a"),
    )
    b = ScientificHypothesis(
        "H1",
        HypothesisKind.CLUSTER,
        "Cluster.",
        ("a", "b"),
    )
    assert a.hypothesis_sha256 == b.hypothesis_sha256


def test_evidence_contract():
    item = EvidenceRecord(
        "E1",
        "H1",
        "J6",
        "a" * 64,
        "anomaly_score",
        EvidencePolarity.SUPPORTS,
        0.8,
        "support",
    )
    assert item.strength == 0.8


def test_evidence_bad_sha():
    with pytest.raises(ValidationError):
        EvidenceRecord(
            "E1",
            "H1",
            "J6",
            "bad",
            "anomaly_score",
            EvidencePolarity.SUPPORTS,
            0.8,
            "support",
        )


def test_evidence_bad_strength():
    with pytest.raises(ValidationError):
        EvidenceRecord(
            "E1",
            "H1",
            "J6",
            "a" * 64,
            "anomaly_score",
            EvidencePolarity.SUPPORTS,
            1.1,
            "support",
        )


def test_assess_supported():
    hypothesis = ScientificHypothesis(
        "H1",
        HypothesisKind.ANOMALY,
        "x",
        ("a",),
    )
    evidence = (
        EvidenceRecord(
            "E1",
            "H1",
            "J6",
            "a" * 64,
            "score",
            EvidencePolarity.SUPPORTS,
            0.8,
            "support",
        ),
    )
    result = assess_evidence(hypothesis, evidence)
    assert result.status == HypothesisStatus.SUPPORTED


def test_assess_contradicted():
    hypothesis = ScientificHypothesis(
        "H1",
        HypothesisKind.ANOMALY,
        "x",
        ("a",),
    )
    evidence = (
        EvidenceRecord(
            "E1",
            "H1",
            "J6",
            "a" * 64,
            "score",
            EvidencePolarity.CONTRADICTS,
            0.8,
            "contradiction",
        ),
    )
    result = assess_evidence(hypothesis, evidence)
    assert result.status == HypothesisStatus.CONTRADICTED


def test_assess_mixed():
    hypothesis = ScientificHypothesis(
        "H1",
        HypothesisKind.ANOMALY,
        "x",
        ("a",),
    )
    evidence = (
        EvidenceRecord(
            "E1",
            "H1",
            "J6",
            "a" * 64,
            "score",
            EvidencePolarity.SUPPORTS,
            0.5,
            "support",
        ),
        EvidenceRecord(
            "E2",
            "H1",
            "J6",
            "b" * 64,
            "score",
            EvidencePolarity.CONTRADICTS,
            0.45,
            "contra",
        ),
    )
    result = assess_evidence(
        hypothesis,
        evidence,
        decisive_margin=0.2,
    )
    assert result.status == HypothesisStatus.MIXED


def test_assess_insufficient():
    hypothesis = ScientificHypothesis(
        "H1",
        HypothesisKind.ANOMALY,
        "x",
        ("a",),
    )
    evidence = (
        EvidenceRecord(
            "E1",
            "H1",
            "J6",
            "a" * 64,
            "score",
            EvidencePolarity.SUPPORTS,
            0.1,
            "support",
        ),
    )
    result = assess_evidence(
        hypothesis,
        evidence,
        minimum_total_strength=0.25,
    )
    assert result.status == HypothesisStatus.INSUFFICIENT


def test_assess_mismatch_rejected():
    hypothesis = ScientificHypothesis(
        "H1",
        HypothesisKind.ANOMALY,
        "x",
        ("a",),
    )
    evidence = (
        EvidenceRecord(
            "E1",
            "OTHER",
            "J6",
            "a" * 64,
            "score",
            EvidencePolarity.SUPPORTS,
            0.8,
            "support",
        ),
    )
    with pytest.raises(ValidationError):
        assess_evidence(hypothesis, evidence)


def test_generate_hypotheses():
    *_, discovery = upstream()
    items = hypotheses_from_discovery(discovery)
    assert len(items) >= 1


def test_generate_anomaly_hypothesis():
    *_, discovery = upstream()
    items = hypotheses_from_discovery(discovery)
    assert any(
        item.kind == HypothesisKind.ANOMALY
        for item in items
    )


def test_generate_cluster_hypothesis():
    *_, discovery = upstream()
    items = hypotheses_from_discovery(discovery)
    assert any(
        item.kind == HypothesisKind.CLUSTER
        for item in items
    )


def test_generate_regime_hypothesis():
    *_, discovery = upstream()
    items = hypotheses_from_discovery(discovery)
    assert any(
        item.kind == HypothesisKind.REGIME
        for item in items
    )


def test_hypothesis_generation_deterministic():
    *_, discovery = upstream()
    a = hypotheses_from_discovery(discovery)
    b = hypotheses_from_discovery(discovery)
    assert [
        item.to_dict()
        for item in a
    ] == [
        item.to_dict()
        for item in b
    ]


def test_generate_evidence():
    *_, inference, ranking, discovery = upstream()
    hypotheses = hypotheses_from_discovery(discovery)
    evidence = evidence_from_discovery(
        hypotheses=hypotheses,
        discovery=discovery,
        ranking=ranking,
        inference=inference,
    )
    assert len(evidence) >= 1


def test_evidence_generation_deterministic():
    *_, inference, ranking, discovery = upstream()
    hypotheses = hypotheses_from_discovery(discovery)

    a = evidence_from_discovery(
        hypotheses=hypotheses,
        discovery=discovery,
        ranking=ranking,
        inference=inference,
    )
    b = evidence_from_discovery(
        hypotheses=tuple(reversed(hypotheses)),
        discovery=discovery,
        ranking=ranking,
        inference=inference,
    )

    assert [
        item.to_dict()
        for item in a
    ] == [
        item.to_dict()
        for item in b
    ]


def test_evidence_provenance_mismatch_rejected():
    *_, inference, ranking, discovery = upstream()

    # Corrupt an identity-bearing J5 provenance field.
    # report_id is intentionally excluded from report_sha256.
    bad = replace(
        ranking,
        statistics_report_sha256="f" * 64,
    )

    hypotheses = hypotheses_from_discovery(discovery)

    with pytest.raises(ValidationError):
        evidence_from_discovery(
            hypotheses=hypotheses,
            discovery=discovery,
            ranking=bad,
            inference=inference,
        )


def test_build_report():
    *_, inference, ranking, discovery = upstream()

    report = ScientificHypothesisEngine().build_report(
        discovery_report=discovery,
        ranking_report=ranking,
        inference_report=inference,
    )

    assert len(report.bundles) >= 1


def test_report_contains_assessments():
    *_, inference, ranking, discovery = upstream()

    report = ScientificHypothesisEngine().build_report(
        discovery_report=discovery,
        ranking_report=ranking,
        inference_report=inference,
    )

    assert all(
        bundle.assessment.hypothesis_id
        == bundle.hypothesis.hypothesis_id
        for bundle in report.bundles
    )


def test_report_sha_stable():
    *_, inference, ranking, discovery = upstream()
    engine = ScientificHypothesisEngine()

    a = engine.build_report(
        discovery_report=discovery,
        ranking_report=ranking,
        inference_report=inference,
    )
    b = engine.build_report(
        discovery_report=discovery,
        ranking_report=ranking,
        inference_report=inference,
    )

    assert a.report_sha256 == b.report_sha256


def test_report_id_stable():
    *_, inference, ranking, discovery = upstream()
    engine = ScientificHypothesisEngine()

    a = engine.build_report(
        discovery_report=discovery,
        ranking_report=ranking,
        inference_report=inference,
    )
    b = engine.build_report(
        discovery_report=discovery,
        ranking_report=ranking,
        inference_report=inference,
    )

    assert a.report_id == b.report_id


def test_custom_report_id():
    *_, inference, ranking, discovery = upstream()

    report = ScientificHypothesisEngine().build_report(
        discovery_report=discovery,
        ranking_report=ranking,
        inference_report=inference,
        report_id="CUSTOM",
    )

    assert report.report_id == "CUSTOM"


def test_report_to_dict():
    *_, inference, ranking, discovery = upstream()

    report = ScientificHypothesisEngine().build_report(
        discovery_report=discovery,
        ranking_report=ranking,
        inference_report=inference,
    )

    payload = report.to_dict()
    assert payload["schema_version"] == "j7.0"
    assert len(payload["report_sha256"]) == 64


def test_report_without_inference():
    *_, _, ranking, discovery = upstream()

    report = ScientificHypothesisEngine().build_report(
        discovery_report=discovery,
        ranking_report=ranking,
        inference_report=None,
    )

    assert report.inference_report_sha256 is None


def test_j6_j5_provenance_rejected():
    *_, inference, ranking, discovery = upstream()

    # Corrupt an identity-bearing J5 provenance field.
    bad = replace(
        ranking,
        statistics_report_sha256="f" * 64,
    )

    with pytest.raises(ValidationError):
        ScientificHypothesisEngine().build_report(
            discovery_report=discovery,
            ranking_report=bad,
            inference_report=inference,
        )


def test_j4_j6_study_provenance_rejected():
    *_, inference, ranking, discovery = upstream()
    bad = replace(
        inference,
        study_sha256="f" * 64,
    )

    with pytest.raises(ValidationError):
        ScientificHypothesisEngine().build_report(
            discovery_report=discovery,
            ranking_report=ranking,
            inference_report=bad,
        )


def test_custom_hypothesis_and_evidence():
    *_, inference, ranking, discovery = upstream()

    hypothesis = ScientificHypothesis(
        "H-CUSTOM",
        HypothesisKind.PERFORMANCE,
        "Model a is consistently superior.",
        ("a",),
    )

    evidence = EvidenceRecord(
        "E-CUSTOM",
        "H-CUSTOM",
        "J5",
        ranking.report_sha256,
        "ranking_profile",
        EvidencePolarity.SUPPORTS,
        0.9,
        "Model a leads the selected metric.",
    )

    report = ScientificHypothesisEngine().build_report(
        discovery_report=discovery,
        ranking_report=ranking,
        inference_report=inference,
        hypotheses=(hypothesis,),
        evidence=(evidence,),
    )

    assert len(report.bundles) == 1
    assert (
        report.bundles[0].assessment.status
        == HypothesisStatus.SUPPORTED
    )


def test_unknown_hypothesis_evidence_rejected():
    *_, inference, ranking, discovery = upstream()

    hypothesis = ScientificHypothesis(
        "H1",
        HypothesisKind.PERFORMANCE,
        "x",
        ("a",),
    )

    evidence = EvidenceRecord(
        "E1",
        "OTHER",
        "J5",
        ranking.report_sha256,
        "ranking",
        EvidencePolarity.SUPPORTS,
        0.9,
        "x",
    )

    with pytest.raises(ValidationError):
        ScientificHypothesisEngine().build_report(
            discovery_report=discovery,
            ranking_report=ranking,
            inference_report=inference,
            hypotheses=(hypothesis,),
            evidence=(evidence,),
        )


def test_duplicate_hypothesis_ids_rejected():
    *_, inference, ranking, discovery = upstream()

    hypothesis = ScientificHypothesis(
        "H1",
        HypothesisKind.PERFORMANCE,
        "x",
        ("a",),
    )

    with pytest.raises(ValidationError):
        ScientificHypothesisEngine().build_report(
            discovery_report=discovery,
            ranking_report=ranking,
            inference_report=inference,
            hypotheses=(hypothesis, hypothesis),
            evidence=(),
        )


def test_hypothesis_permutation_invariance():
    *_, inference, ranking, discovery = upstream()
    hypotheses = hypotheses_from_discovery(discovery)
    evidence = evidence_from_discovery(
        hypotheses=hypotheses,
        discovery=discovery,
        ranking=ranking,
        inference=inference,
    )

    engine = ScientificHypothesisEngine()

    a = engine.build_report(
        discovery_report=discovery,
        ranking_report=ranking,
        inference_report=inference,
        hypotheses=hypotheses,
        evidence=evidence,
    )

    b = engine.build_report(
        discovery_report=discovery,
        ranking_report=ranking,
        inference_report=inference,
        hypotheses=tuple(reversed(hypotheses)),
        evidence=tuple(reversed(evidence)),
    )

    assert a.report_sha256 == b.report_sha256


def test_bundle_order_canonical():
    *_, inference, ranking, discovery = upstream()

    report = ScientificHypothesisEngine().build_report(
        discovery_report=discovery,
        ranking_report=ranking,
        inference_report=inference,
    )

    ids = [
        bundle.hypothesis.hypothesis_id
        for bundle in report.bundles
    ]

    assert ids == sorted(ids)


def test_assessment_sha():
    hypothesis = ScientificHypothesis(
        "H1",
        HypothesisKind.ANOMALY,
        "x",
        ("a",),
    )

    result = assess_evidence(
        hypothesis,
        (
            EvidenceRecord(
                "E1",
                "H1",
                "J6",
                "a" * 64,
                "score",
                EvidencePolarity.SUPPORTS,
                0.8,
                "x",
            ),
        ),
    )

    assert len(result.assessment_sha256) == 64


def test_hypothesis_sha():
    hypothesis = ScientificHypothesis(
        "H1",
        HypothesisKind.ANOMALY,
        "x",
        ("a",),
    )
    assert len(hypothesis.hypothesis_sha256) == 64


def test_evidence_sha():
    evidence = EvidenceRecord(
        "E1",
        "H1",
        "J6",
        "a" * 64,
        "score",
        EvidencePolarity.SUPPORTS,
        0.8,
        "x",
    )
    assert len(evidence.evidence_sha256) == 64


def test_neutral_only_is_insufficient():
    hypothesis = ScientificHypothesis(
        "H1",
        HypothesisKind.ANOMALY,
        "x",
        ("a",),
    )
    evidence = (
        EvidenceRecord(
            "E1",
            "H1",
            "J6",
            "a" * 64,
            "score",
            EvidencePolarity.NEUTRAL,
            1.0,
            "neutral",
        ),
    )
    result = assess_evidence(hypothesis, evidence)
    assert result.status == HypothesisStatus.INSUFFICIENT


def test_decisive_margin_support():
    hypothesis = ScientificHypothesis(
        "H1",
        HypothesisKind.ANOMALY,
        "x",
        ("a",),
    )
    evidence = (
        EvidenceRecord(
            "E1",
            "H1",
            "J6",
            "a" * 64,
            "score",
            EvidencePolarity.SUPPORTS,
            0.8,
            "support",
        ),
        EvidenceRecord(
            "E2",
            "H1",
            "J6",
            "b" * 64,
            "score",
            EvidencePolarity.CONTRADICTS,
            0.2,
            "contra",
        ),
    )
    result = assess_evidence(
        hypothesis,
        evidence,
        decisive_margin=0.15,
    )
    assert result.status == HypothesisStatus.SUPPORTED


def test_report_records_upstream_shas():
    *_, inference, ranking, discovery = upstream()

    report = ScientificHypothesisEngine().build_report(
        discovery_report=discovery,
        ranking_report=ranking,
        inference_report=inference,
    )

    assert (
        report.discovery_report_sha256
        == discovery.report_sha256
    )
    assert (
        report.ranking_report_sha256
        == ranking.report_sha256
    )
    assert (
        report.inference_report_sha256
        == inference.report_sha256
    )
