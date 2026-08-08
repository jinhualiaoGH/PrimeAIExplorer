from dataclasses import replace

import pytest

from comparative_science import (
    BehavioralDiscoveryEngine,
    BehavioralRankingEngine,
    BehavioralFeatureVector,
    CellMetricObservation,
    ComparativeStatisticsEngine,
    ComparativeStudyDefinition,
    DiscoveryPolicy,
    ExperimentalMatrixBuilder,
    MetricDirection,
    ModelTargetRef,
    ReplicationPolicy,
    StudyAxis,
    StudyInputRef,
    StudyMetricSpec,
    build_behavioral_clusters,
    build_pareto_front,
    detect_regime_transitions,
    euclidean_distance,
    normalize_feature_vectors,
    score_anomalies,
)
from kernel.exceptions import ValidationError


def study():
    return ComparativeStudyDefinition(
        study_id="STUDY-J6",
        title="J6 discovery study",
        task_family="behavioral_discovery",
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
            key = (
                cell.target.target_id,
                window,
                cell.repetition,
                metric_id,
            )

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
                    value=values[key],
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

    ranking = BehavioralRankingEngine().build_report(
        study=s,
        statistics_report=stats,
    )

    return s, m, obs, stats, ranking


def test_policy_default():
    policy = DiscoveryPolicy()
    assert policy.cluster_distance_threshold == 1.5


def test_policy_negative_cluster_rejected():
    with pytest.raises(ValidationError):
        DiscoveryPolicy(cluster_distance_threshold=-1.0)


def test_policy_negative_anomaly_rejected():
    with pytest.raises(ValidationError):
        DiscoveryPolicy(anomaly_z_threshold=-1.0)


def test_policy_negative_regime_rejected():
    with pytest.raises(ValidationError):
        DiscoveryPolicy(regime_change_threshold=-1.0)


def test_feature_vector_order_normalized():
    a = BehavioralFeatureVector(
        "a",
        (("y", 2.0), ("x", 1.0)),
    )
    b = BehavioralFeatureVector(
        "a",
        (("x", 1.0), ("y", 2.0)),
    )
    assert a.vector_sha256 == b.vector_sha256


def test_feature_vector_duplicate_rejected():
    with pytest.raises(ValidationError):
        BehavioralFeatureVector(
            "a",
            (("x", 1.0), ("x", 2.0)),
        )


def test_euclidean_distance():
    value = euclidean_distance(
        {"x": 0.0, "y": 0.0},
        {"x": 3.0, "y": 4.0},
    )
    assert value == 5.0


def test_euclidean_requires_same_features():
    with pytest.raises(ValidationError):
        euclidean_distance(
            {"x": 0.0},
            {"y": 0.0},
        )


def test_normalize_vectors():
    vectors = normalize_feature_vectors(
        {
            "a": {"x": 1.0, "y": 2.0},
            "b": {"x": 2.0, "y": 4.0},
        }
    )
    assert len(vectors) == 2


def test_normalize_zero_variance():
    vectors = normalize_feature_vectors(
        {
            "a": {"x": 1.0},
            "b": {"x": 1.0},
        }
    )
    assert all(v.feature_map["x"] == 0.0 for v in vectors)


def test_normalize_incomplete_rejected():
    with pytest.raises(ValidationError):
        normalize_feature_vectors(
            {
                "a": {"x": 1.0, "y": 2.0},
                "b": {"x": 1.0},
            }
        )


def test_clusters_close_targets():
    vectors = (
        BehavioralFeatureVector("a", (("x", 0.0),)),
        BehavioralFeatureVector("b", (("x", 0.1),)),
        BehavioralFeatureVector("c", (("x", 5.0),)),
    )
    clusters = build_behavioral_clusters(
        vectors,
        distance_threshold=0.5,
    )
    memberships = sorted(
        cluster.target_ids
        for cluster in clusters
    )
    assert memberships == [
        ("a", "b"),
        ("c",),
    ]


def test_clusters_threshold_zero():
    vectors = (
        BehavioralFeatureVector("a", (("x", 0.0),)),
        BehavioralFeatureVector("b", (("x", 0.0),)),
    )
    clusters = build_behavioral_clusters(
        vectors,
        distance_threshold=0.0,
    )
    assert len(clusters) == 1


def test_cluster_sha_stable():
    vectors = (
        BehavioralFeatureVector("a", (("x", 0.0),)),
        BehavioralFeatureVector("b", (("x", 0.1),)),
    )
    a = build_behavioral_clusters(
        vectors,
        distance_threshold=1.0,
    )
    b = build_behavioral_clusters(
        tuple(reversed(vectors)),
        distance_threshold=1.0,
    )
    assert a[0].cluster_sha256 == b[0].cluster_sha256


def test_anomaly_scores():
    vectors = (
        BehavioralFeatureVector("a", (("x", 0.0),)),
        BehavioralFeatureVector("b", (("x", 0.1),)),
        BehavioralFeatureVector("c", (("x", 5.0),)),
    )
    records = score_anomalies(
        vectors,
        z_threshold=1.0,
    )
    c = next(x for x in records if x.target_id == "c")
    assert c.anomalous


def test_anomaly_zero_spread():
    vectors = (
        BehavioralFeatureVector("a", (("x", 0.0),)),
        BehavioralFeatureVector("b", (("x", 0.0),)),
    )
    records = score_anomalies(
        vectors,
        z_threshold=1.0,
    )
    assert all(x.z_score == 0.0 for x in records)


def test_regime_transitions():
    s, m, obs, _, _ = upstream()
    transitions = detect_regime_transitions(
        study=s,
        matrix=m,
        observations=obs,
        axis_id="window_size",
        threshold=1.0,
    )
    assert len(transitions) == 2


def test_regime_unknown_axis_rejected():
    s, m, obs, _, _ = upstream()
    with pytest.raises(ValidationError):
        detect_regime_transitions(
            study=s,
            matrix=m,
            observations=obs,
            axis_id="missing",
            threshold=1.0,
        )


def test_regime_unordered_axis_rejected():
    s = replace(
        study(),
        axes=(
            StudyAxis(
                "window_size",
                (4, 8, 16),
                ordered=False,
            ),
        ),
    )
    m = ExperimentalMatrixBuilder().build(s)
    obs = observations(s, m)

    with pytest.raises(ValidationError):
        detect_regime_transitions(
            study=s,
            matrix=m,
            observations=obs,
            axis_id="window_size",
            threshold=1.0,
        )


def test_build_discovery_report():
    s, m, obs, stats, ranking = upstream()
    report = BehavioralDiscoveryEngine().build_report(
        study=s,
        matrix=m,
        observations=obs,
        statistics_report=stats,
        ranking_report=ranking,
        policy=DiscoveryPolicy(
            primary_axis_id="window_size",
        ),
    )
    assert len(report.feature_vectors) == 3


def test_discovery_clusters_present():
    s, m, obs, stats, ranking = upstream()
    report = BehavioralDiscoveryEngine().build_report(
        study=s,
        matrix=m,
        observations=obs,
        statistics_report=stats,
        ranking_report=ranking,
    )
    assert len(report.clusters) >= 1


def test_discovery_anomalies_present():
    s, m, obs, stats, ranking = upstream()
    report = BehavioralDiscoveryEngine().build_report(
        study=s,
        matrix=m,
        observations=obs,
        statistics_report=stats,
        ranking_report=ranking,
    )
    assert len(report.anomalies) == 3


def test_discovery_regime_present_when_axis_requested():
    s, m, obs, stats, ranking = upstream()
    report = BehavioralDiscoveryEngine().build_report(
        study=s,
        matrix=m,
        observations=obs,
        statistics_report=stats,
        ranking_report=ranking,
        policy=DiscoveryPolicy(
            primary_axis_id="window_size",
            regime_change_threshold=0.5,
        ),
    )
    assert len(report.regime_transitions) == 2


def test_discovery_no_regime_without_axis():
    s, m, obs, stats, ranking = upstream()
    report = BehavioralDiscoveryEngine().build_report(
        study=s,
        matrix=m,
        observations=obs,
        statistics_report=stats,
        ranking_report=ranking,
    )
    assert report.regime_transitions == ()


def test_discovery_report_sha_stable():
    s, m, obs, stats, ranking = upstream()
    engine = BehavioralDiscoveryEngine()

    a = engine.build_report(
        study=s,
        matrix=m,
        observations=obs,
        statistics_report=stats,
        ranking_report=ranking,
        policy=DiscoveryPolicy(
            primary_axis_id="window_size",
        ),
    )

    b = engine.build_report(
        study=s,
        matrix=m,
        observations=tuple(reversed(obs)),
        statistics_report=stats,
        ranking_report=ranking,
        policy=DiscoveryPolicy(
            primary_axis_id="window_size",
        ),
    )

    assert a.report_sha256 == b.report_sha256


def test_discovery_report_id_stable():
    s, m, obs, stats, ranking = upstream()
    engine = BehavioralDiscoveryEngine()

    a = engine.build_report(
        study=s,
        matrix=m,
        observations=obs,
        statistics_report=stats,
        ranking_report=ranking,
    )

    b = engine.build_report(
        study=s,
        matrix=m,
        observations=tuple(reversed(obs)),
        statistics_report=stats,
        ranking_report=ranking,
    )

    assert a.report_id == b.report_id


def test_discovery_custom_report_id():
    s, m, obs, stats, ranking = upstream()
    report = BehavioralDiscoveryEngine().build_report(
        study=s,
        matrix=m,
        observations=obs,
        statistics_report=stats,
        ranking_report=ranking,
        report_id="CUSTOM",
    )
    assert report.report_id == "CUSTOM"


def test_discovery_to_dict():
    s, m, obs, stats, ranking = upstream()
    report = BehavioralDiscoveryEngine().build_report(
        study=s,
        matrix=m,
        observations=obs,
        statistics_report=stats,
        ranking_report=ranking,
    )
    payload = report.to_dict()
    assert payload["schema_version"] == "j6.0"
    assert len(payload["report_sha256"]) == 64


def test_statistics_study_mismatch_rejected():
    s, m, obs, stats, ranking = upstream()
    wrong = replace(s, title="wrong")

    with pytest.raises(ValidationError):
        BehavioralDiscoveryEngine().build_report(
            study=wrong,
            matrix=m,
            observations=obs,
            statistics_report=stats,
            ranking_report=ranking,
        )


def test_statistics_matrix_mismatch_rejected():
    s, m, obs, stats, ranking = upstream()
    bad = replace(
        stats,
        matrix_sha256="f" * 64,
    )

    with pytest.raises(ValidationError):
        BehavioralDiscoveryEngine().build_report(
            study=s,
            matrix=m,
            observations=obs,
            statistics_report=bad,
            ranking_report=ranking,
        )


def test_ranking_statistics_provenance_mismatch_rejected():
    s, m, obs, stats, ranking = upstream()
    bad = replace(
        ranking,
        statistics_report_sha256="f" * 64,
    )

    with pytest.raises(ValidationError):
        BehavioralDiscoveryEngine().build_report(
            study=s,
            matrix=m,
            observations=obs,
            statistics_report=stats,
            ranking_report=bad,
        )


def test_unknown_cell_rejected():
    s, m, obs, stats, ranking = upstream()
    bad = list(obs)
    bad[0] = replace(
        bad[0],
        cell_id="UNKNOWN",
    )

    with pytest.raises(ValidationError):
        BehavioralDiscoveryEngine().build_report(
            study=s,
            matrix=m,
            observations=bad,
            statistics_report=stats,
            ranking_report=ranking,
        )


def test_wrong_target_rejected():
    s, m, obs, stats, ranking = upstream()
    bad = list(obs)
    bad[0] = replace(
        bad[0],
        target_id="wrong",
    )

    with pytest.raises(ValidationError):
        BehavioralDiscoveryEngine().build_report(
            study=s,
            matrix=m,
            observations=bad,
            statistics_report=stats,
            ranking_report=ranking,
        )


def test_duplicate_observation_rejected():
    s, m, obs, stats, ranking = upstream()
    bad = list(obs)
    bad.append(
        replace(
            bad[0],
            observation_id="EXTRA",
        )
    )

    with pytest.raises(ValidationError):
        BehavioralDiscoveryEngine().build_report(
            study=s,
            matrix=m,
            observations=bad,
            statistics_report=stats,
            ranking_report=ranking,
        )


def test_policy_change_changes_report():
    s, m, obs, stats, ranking = upstream()
    engine = BehavioralDiscoveryEngine()

    a = engine.build_report(
        study=s,
        matrix=m,
        observations=obs,
        statistics_report=stats,
        ranking_report=ranking,
        policy=DiscoveryPolicy(
            cluster_distance_threshold=0.5,
        ),
    )

    b = engine.build_report(
        study=s,
        matrix=m,
        observations=obs,
        statistics_report=stats,
        ranking_report=ranking,
        policy=DiscoveryPolicy(
            cluster_distance_threshold=3.0,
        ),
    )

    assert a.report_sha256 != b.report_sha256


def test_feature_vectors_sorted_by_target():
    s, m, obs, stats, ranking = upstream()
    report = BehavioralDiscoveryEngine().build_report(
        study=s,
        matrix=m,
        observations=obs,
        statistics_report=stats,
        ranking_report=ranking,
    )

    assert [
        item.target_id
        for item in report.feature_vectors
    ] == ["a", "b", "c"]


def test_anomaly_records_sorted_by_target():
    s, m, obs, stats, ranking = upstream()
    report = BehavioralDiscoveryEngine().build_report(
        study=s,
        matrix=m,
        observations=obs,
        statistics_report=stats,
        ranking_report=ranking,
    )

    assert [
        item.target_id
        for item in report.anomalies
    ] == ["a", "b", "c"]


def test_cluster_input_permutation_invariance():
    vectors = (
        BehavioralFeatureVector("c", (("x", 5.0),)),
        BehavioralFeatureVector("a", (("x", 0.0),)),
        BehavioralFeatureVector("b", (("x", 0.1),)),
    )

    a = build_behavioral_clusters(
        vectors,
        distance_threshold=0.5,
    )
    b = build_behavioral_clusters(
        tuple(reversed(vectors)),
        distance_threshold=0.5,
    )

    assert [
        item.to_dict()
        for item in a
    ] == [
        item.to_dict()
        for item in b
    ]


def test_anomaly_input_permutation_invariance():
    vectors = (
        BehavioralFeatureVector("c", (("x", 5.0),)),
        BehavioralFeatureVector("a", (("x", 0.0),)),
        BehavioralFeatureVector("b", (("x", 0.1),)),
    )

    a = score_anomalies(
        vectors,
        z_threshold=1.0,
    )
    b = score_anomalies(
        tuple(reversed(vectors)),
        z_threshold=1.0,
    )

    assert [
        item.to_dict()
        for item in a
    ] == [
        item.to_dict()
        for item in b
    ]


def test_regime_transition_order_matches_axis_order():
    s, m, obs, _, _ = upstream()

    transitions = detect_regime_transitions(
        study=s,
        matrix=m,
        observations=obs,
        axis_id="window_size",
        threshold=0.0,
    )

    assert [
        (item.left_value, item.right_value)
        for item in transitions
    ] == [
        (4, 8),
        (8, 16),
    ]


def test_regime_high_threshold_suppresses_triggers():
    s, m, obs, _, _ = upstream()

    transitions = detect_regime_transitions(
        study=s,
        matrix=m,
        observations=obs,
        axis_id="window_size",
        threshold=100.0,
    )

    assert not any(
        item.triggered
        for item in transitions
    )


def test_regime_low_threshold_triggers_all_positive_changes():
    s, m, obs, _, _ = upstream()

    transitions = detect_regime_transitions(
        study=s,
        matrix=m,
        observations=obs,
        axis_id="window_size",
        threshold=0.0,
    )

    assert all(
        item.triggered
        for item in transitions
    )


def test_discovery_records_upstream_shas():
    s, m, obs, stats, ranking = upstream()

    report = BehavioralDiscoveryEngine().build_report(
        study=s,
        matrix=m,
        observations=obs,
        statistics_report=stats,
        ranking_report=ranking,
    )

    assert (
        report.statistics_report_sha256
        == stats.report_sha256
    )
    assert (
        report.ranking_report_sha256
        == ranking.report_sha256
    )


def test_discovery_requires_observations():
    s, m, _, stats, ranking = upstream()

    with pytest.raises(ValidationError):
        BehavioralDiscoveryEngine().build_report(
            study=s,
            matrix=m,
            observations=(),
            statistics_report=stats,
            ranking_report=ranking,
        )
