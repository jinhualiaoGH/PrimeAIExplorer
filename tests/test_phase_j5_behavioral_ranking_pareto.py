from dataclasses import replace

import pytest

from comparative_science import (
    BehavioralRankingEngine,
    ComparativeStatisticsEngine,
    ComparativeStudyDefinition,
    MetricDirection,
    ModelTargetRef,
    PairwiseOutcome,
    RankingMethod,
    RankingPolicy,
    ReplicationPolicy,
    StatisticalInferenceEngine,
    StudyInputRef,
    StudyMetricSpec,
    ExperimentalMatrixBuilder,
    CellMetricObservation,
    build_pareto_front,
    dominance_relation,
)
from kernel.exceptions import ValidationError


def study():
    return ComparativeStudyDefinition(
        study_id="STUDY-J5",
        title="J5 ranking study",
        task_family="comparison",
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
        replication_policy=ReplicationPolicy(
            repetitions=2,
            minimum_successes=1,
        ),
    )


def observations(s, matrix):
    values = {
        ("a", 1, "accuracy"): 0.90,
        ("a", 2, "accuracy"): 0.92,
        ("b", 1, "accuracy"): 0.86,
        ("b", 2, "accuracy"): 0.88,
        ("c", 1, "accuracy"): 0.82,
        ("c", 2, "accuracy"): 0.84,

        ("a", 1, "latency"): 2.4,
        ("a", 2, "latency"): 2.6,
        ("b", 1, "latency"): 1.8,
        ("b", 2, "latency"): 2.0,
        ("c", 1, "latency"): 1.2,
        ("c", 2, "latency"): 1.4,
    }

    result = []
    for cell in matrix.cells:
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
                            cell.repetition,
                            metric_id,
                        )
                    ],
                    repetition=cell.repetition,
                    coordinate=cell.coordinate.to_dict(),
                )
            )
    return tuple(result)


def reports():
    s = study()
    m = ExperimentalMatrixBuilder().build(s)
    obs = observations(s, m)

    stats = ComparativeStatisticsEngine().build_report(
        study=s,
        matrix=m,
        observations=obs,
    )

    infer = StatisticalInferenceEngine().build_report(
        study=s,
        matrix=m,
        observations=obs,
        bootstrap_resamples=200,
        paired=True,
    )
    return s, m, obs, stats, infer


def test_ranking_policy_default():
    assert RankingPolicy().method == RankingMethod.METRIC_VALUE


def test_ranking_policy_string():
    assert RankingPolicy(method="metric_value").method == RankingMethod.METRIC_VALUE


def test_ranking_policy_bad_method():
    with pytest.raises(ValidationError):
        RankingPolicy(method="bad")


def test_ranking_policy_bad_alpha():
    with pytest.raises(ValidationError):
        RankingPolicy(significance_alpha=0.0)


def test_ranking_policy_bad_tolerance():
    with pytest.raises(ValidationError):
        RankingPolicy(tie_tolerance=-1.0)


def test_dominance_left_dominates():
    relation = dominance_relation(
        left_target_id="a",
        right_target_id="b",
        left_values={"accuracy": 0.9, "latency": 1.0},
        right_values={"accuracy": 0.8, "latency": 2.0},
        directions={
            "accuracy": MetricDirection.HIGHER_IS_BETTER,
            "latency": MetricDirection.LOWER_IS_BETTER,
        },
    )
    assert relation is not None
    assert relation.dominator_target_id == "a"


def test_dominance_tradeoff_none():
    relation = dominance_relation(
        left_target_id="a",
        right_target_id="b",
        left_values={"accuracy": 0.9, "latency": 2.0},
        right_values={"accuracy": 0.8, "latency": 1.0},
        directions={
            "accuracy": MetricDirection.HIGHER_IS_BETTER,
            "latency": MetricDirection.LOWER_IS_BETTER,
        },
    )
    assert relation is None


def test_dominance_equal_only_none():
    relation = dominance_relation(
        left_target_id="a",
        right_target_id="b",
        left_values={"accuracy": 0.9},
        right_values={"accuracy": 0.9},
        directions={
            "accuracy": MetricDirection.HIGHER_IS_BETTER,
        },
    )
    assert relation is None


def test_dominance_tolerance():
    relation = dominance_relation(
        left_target_id="a",
        right_target_id="b",
        left_values={"accuracy": 0.9001, "latency": 1.0},
        right_values={"accuracy": 0.9000, "latency": 2.0},
        directions={
            "accuracy": MetricDirection.HIGHER_IS_BETTER,
            "latency": MetricDirection.LOWER_IS_BETTER,
        },
        tolerance=0.001,
    )
    assert relation is not None
    assert relation.equal_metrics == ("accuracy",)


def test_pareto_tradeoff_all_optimal():
    front = build_pareto_front(
        target_values={
            "a": {"accuracy": 0.9, "latency": 2.0},
            "b": {"accuracy": 0.8, "latency": 1.0},
        },
        directions={
            "accuracy": MetricDirection.HIGHER_IS_BETTER,
            "latency": MetricDirection.LOWER_IS_BETTER,
        },
    )
    assert front.target_ids == ("a", "b")


def test_pareto_dominated_removed():
    front = build_pareto_front(
        target_values={
            "a": {"accuracy": 0.9, "latency": 1.0},
            "b": {"accuracy": 0.8, "latency": 2.0},
        },
        directions={
            "accuracy": MetricDirection.HIGHER_IS_BETTER,
            "latency": MetricDirection.LOWER_IS_BETTER,
        },
    )
    assert front.target_ids == ("a",)


def test_pareto_sha_stable():
    kwargs = dict(
        target_values={
            "b": {"accuracy": 0.8},
            "a": {"accuracy": 0.9},
        },
        directions={"accuracy": MetricDirection.HIGHER_IS_BETTER},
    )
    a = build_pareto_front(**kwargs)
    b = build_pareto_front(**kwargs)
    assert a.pareto_sha256 == b.pareto_sha256


def test_build_ranking_report():
    s, _, _, stats, infer = reports()
    report = BehavioralRankingEngine().build_report(
        study=s,
        statistics_report=stats,
        inference_report=infer,
    )
    assert len(report.metric_rankings) == 2


def test_accuracy_rank_order():
    s, _, _, stats, infer = reports()
    report = BehavioralRankingEngine().build_report(
        study=s,
        statistics_report=stats,
        inference_report=infer,
    )
    ranking = next(x for x in report.metric_rankings if x.metric_id == "accuracy")
    assert [x.target_id for x in ranking.entries] == ["a", "b", "c"]


def test_latency_rank_order():
    s, _, _, stats, infer = reports()
    report = BehavioralRankingEngine().build_report(
        study=s,
        statistics_report=stats,
        inference_report=infer,
    )
    ranking = next(x for x in report.metric_rankings if x.metric_id == "latency")
    assert [x.target_id for x in ranking.entries] == ["c", "b", "a"]


def test_rank_numbers():
    s, _, _, stats, infer = reports()
    report = BehavioralRankingEngine().build_report(
        study=s,
        statistics_report=stats,
        inference_report=infer,
    )
    ranking = next(x for x in report.metric_rankings if x.metric_id == "accuracy")
    assert [x.rank for x in ranking.entries] == [1, 2, 3]


def test_pareto_all_three_tradeoff_optimal():
    s, _, _, stats, infer = reports()
    report = BehavioralRankingEngine().build_report(
        study=s,
        statistics_report=stats,
        inference_report=infer,
    )
    assert report.pareto_front.target_ids == ("a", "b", "c")


def test_profiles_exist():
    s, _, _, stats, infer = reports()
    report = BehavioralRankingEngine().build_report(
        study=s,
        statistics_report=stats,
        inference_report=infer,
    )
    assert len(report.profiles) == 3


def test_profiles_metric_ranks():
    s, _, _, stats, infer = reports()
    report = BehavioralRankingEngine().build_report(
        study=s,
        statistics_report=stats,
        inference_report=infer,
    )
    a = next(x for x in report.profiles if x.target_id == "a")
    assert ("accuracy", 1) in a.metric_ranks
    assert ("latency", 3) in a.metric_ranks


def test_report_sha_stable():
    s, _, _, stats, infer = reports()
    engine = BehavioralRankingEngine()
    a = engine.build_report(
        study=s,
        statistics_report=stats,
        inference_report=infer,
    )
    b = engine.build_report(
        study=s,
        statistics_report=stats,
        inference_report=infer,
    )
    assert a.report_sha256 == b.report_sha256


def test_report_id_stable():
    s, _, _, stats, infer = reports()
    engine = BehavioralRankingEngine()
    a = engine.build_report(
        study=s,
        statistics_report=stats,
        inference_report=infer,
    )
    b = engine.build_report(
        study=s,
        statistics_report=stats,
        inference_report=infer,
    )
    assert a.report_id == b.report_id


def test_custom_report_id():
    s, _, _, stats, infer = reports()
    report = BehavioralRankingEngine().build_report(
        study=s,
        statistics_report=stats,
        inference_report=infer,
        report_id="CUSTOM",
    )
    assert report.report_id == "CUSTOM"


def test_report_to_dict():
    s, _, _, stats, infer = reports()
    report = BehavioralRankingEngine().build_report(
        study=s,
        statistics_report=stats,
        inference_report=infer,
    )
    payload = report.to_dict()
    assert payload["schema_version"] == "j5.0"
    assert len(payload["report_sha256"]) == 64


def test_statistics_study_mismatch_rejected():
    s, _, _, stats, infer = reports()
    wrong = replace(s, title="wrong")
    with pytest.raises(ValidationError):
        BehavioralRankingEngine().build_report(
            study=wrong,
            statistics_report=stats,
            inference_report=infer,
        )


def test_inference_study_mismatch_rejected():
    s, _, _, stats, infer = reports()
    bad = replace(infer, study_sha256="f" * 64)
    with pytest.raises(ValidationError):
        BehavioralRankingEngine().build_report(
            study=s,
            statistics_report=stats,
            inference_report=bad,
        )


def test_significance_aware_requires_inference():
    s, _, _, stats, _ = reports()
    with pytest.raises(ValidationError):
        BehavioralRankingEngine().build_report(
            study=s,
            statistics_report=stats,
            policy=RankingPolicy(
                method=RankingMethod.SIGNIFICANCE_AWARE,
            ),
        )


def test_metric_value_policy_does_not_require_inference():
    s, _, _, stats, _ = reports()
    report = BehavioralRankingEngine().build_report(
        study=s,
        statistics_report=stats,
    )
    assert report.inference_report_sha256 is None


def test_tie_tolerance_creates_tie():
    s, _, _, stats, infer = reports()
    report = BehavioralRankingEngine().build_report(
        study=s,
        statistics_report=stats,
        inference_report=infer,
        policy=RankingPolicy(tie_tolerance=0.05),
    )
    ranking = next(x for x in report.metric_rankings if x.metric_id == "accuracy")
    assert ranking.entries[0].rank == 1
    assert ranking.entries[1].rank == 1
    assert ranking.entries[0].tied
    assert ranking.entries[1].tied


def test_ranking_sha():
    s, _, _, stats, infer = reports()
    report = BehavioralRankingEngine().build_report(
        study=s,
        statistics_report=stats,
        inference_report=infer,
    )
    assert all(len(x.ranking_sha256) == 64 for x in report.metric_rankings)


def test_policy_change_changes_report():
    s, _, _, stats, infer = reports()
    engine = BehavioralRankingEngine()
    a = engine.build_report(
        study=s,
        statistics_report=stats,
        inference_report=infer,
        policy=RankingPolicy(tie_tolerance=0.0),
    )
    b = engine.build_report(
        study=s,
        statistics_report=stats,
        inference_report=infer,
        policy=RankingPolicy(tie_tolerance=0.1),
    )
    assert a.report_sha256 != b.report_sha256


def test_pareto_dominance_profile():
    s, _, _, stats, infer = reports()

    # Build an artificial statistics report where a dominates b and c.
    summaries = []
    from comparative_science import TargetMetricSummary, summarize, ComparativeStatisticsReport

    for target_id, acc, lat in (
        ("a", 0.95, 1.0),
        ("b", 0.85, 2.0),
        ("c", 0.80, 3.0),
    ):
        summaries.append(
            TargetMetricSummary(
                target_id,
                "accuracy",
                MetricDirection.HIGHER_IS_BETTER,
                summarize((acc, acc)),
            )
        )
        summaries.append(
            TargetMetricSummary(
                target_id,
                "latency",
                MetricDirection.LOWER_IS_BETTER,
                summarize((lat, lat)),
            )
        )

    fake = ComparativeStatisticsReport(
        report_id="S",
        study_id=s.study_id,
        study_sha256=s.study_sha256,
        matrix_id=stats.matrix_id,
        matrix_sha256=stats.matrix_sha256,
        observation_count=12,
        target_metric_summaries=tuple(summaries),
        pairwise_comparisons=(),
    )

    report = BehavioralRankingEngine().build_report(
        study=s,
        statistics_report=fake,
    )

    a = next(x for x in report.profiles if x.target_id == "a")
    assert a.pareto_optimal
    assert a.dominates == ("b", "c")


def test_input_permutation_invariance():
    s = study()
    m = ExperimentalMatrixBuilder().build(s)
    obs = observations(s, m)

    # Permute the actual scientific observations and let the
    # frozen J3 engine canonicalize them independently.
    stats_a = ComparativeStatisticsEngine().build_report(
        study=s,
        matrix=m,
        observations=obs,
    )

    stats_b = ComparativeStatisticsEngine().build_report(
        study=s,
        matrix=m,
        observations=tuple(reversed(obs)),
    )

    # J3 itself guarantees observation-order invariance.
    assert stats_a.report_sha256 == stats_b.report_sha256

    infer_a = StatisticalInferenceEngine().build_report(
        study=s,
        matrix=m,
        observations=obs,
        bootstrap_resamples=200,
        paired=True,
    )

    infer_b = StatisticalInferenceEngine().build_report(
        study=s,
        matrix=m,
        observations=tuple(reversed(obs)),
        bootstrap_resamples=200,
        paired=True,
    )

    # J4 also guarantees observation-order invariance.
    assert infer_a.report_sha256 == infer_b.report_sha256

    engine = BehavioralRankingEngine()

    report_a = engine.build_report(
        study=s,
        statistics_report=stats_a,
        inference_report=infer_a,
    )

    report_b = engine.build_report(
        study=s,
        statistics_report=stats_b,
        inference_report=infer_b,
    )

    assert report_a.statistics_report_sha256 == stats_a.report_sha256
    assert report_b.statistics_report_sha256 == stats_b.report_sha256
    assert report_a.inference_report_sha256 == infer_a.report_sha256
    assert report_b.inference_report_sha256 == infer_b.report_sha256

    assert report_a.report_id == report_b.report_id
    assert report_a.report_sha256 == report_b.report_sha256

def test_descriptive_metric_excluded_from_ranking():
    base = study()
    extended = replace(
        base,
        metrics=base.metrics + (
            StudyMetricSpec(
                "entropy",
                MetricDirection.DESCRIPTIVE,
            ),
        ),
    )
    matrix = ExperimentalMatrixBuilder().build(extended)

    obs = []
    for cell in matrix.cells:
        for metric_id, value in (
            ("accuracy", 0.8),
            ("latency", 2.0),
            ("entropy", 1.2),
        ):
            obs.append(
                CellMetricObservation(
                    observation_id=f"{cell.cell_id}-{metric_id}",
                    study_id=extended.study_id,
                    study_sha256=extended.study_sha256,
                    matrix_id=matrix.matrix_id,
                    matrix_sha256=matrix.matrix_sha256,
                    cell_id=cell.cell_id,
                    target_id=cell.target.target_id,
                    metric_id=metric_id,
                    value=value,
                    repetition=cell.repetition,
                    coordinate=cell.coordinate.to_dict(),
                )
            )

    stats = ComparativeStatisticsEngine().build_report(
        study=extended,
        matrix=matrix,
        observations=obs,
    )

    report = BehavioralRankingEngine().build_report(
        study=extended,
        statistics_report=stats,
    )

    assert {x.metric_id for x in report.metric_rankings} == {
        "accuracy",
        "latency",
    }


def test_pareto_ignores_descriptive_metric():
    front = build_pareto_front(
        target_values={
            "a": {"accuracy": 0.9, "entropy": 5.0},
            "b": {"accuracy": 0.8, "entropy": 1.0},
        },
        directions={
            "accuracy": MetricDirection.HIGHER_IS_BETTER,
            "entropy": MetricDirection.DESCRIPTIVE,
        },
    )
    assert front.target_ids == ("a",)


def test_report_profiles_sorted():
    s, _, _, stats, infer = reports()
    report = BehavioralRankingEngine().build_report(
        study=s,
        statistics_report=stats,
        inference_report=infer,
    )
    assert [x.target_id for x in report.profiles] == ["a", "b", "c"]


def test_front_relations_sorted():
    front = build_pareto_front(
        target_values={
            "c": {"accuracy": 0.7},
            "a": {"accuracy": 0.9},
            "b": {"accuracy": 0.8},
        },
        directions={"accuracy": MetricDirection.HIGHER_IS_BETTER},
    )
    pairs = [
        (x.dominator_target_id, x.dominated_target_id)
        for x in front.dominance_relations
    ]
    assert pairs == sorted(pairs)


def test_report_inference_sha_recorded():
    s, _, _, stats, infer = reports()
    report = BehavioralRankingEngine().build_report(
        study=s,
        statistics_report=stats,
        inference_report=infer,
    )
    assert report.inference_report_sha256 == infer.report_sha256


def test_report_statistics_sha_recorded():
    s, _, _, stats, infer = reports()
    report = BehavioralRankingEngine().build_report(
        study=s,
        statistics_report=stats,
        inference_report=infer,
    )
    assert report.statistics_report_sha256 == stats.report_sha256
