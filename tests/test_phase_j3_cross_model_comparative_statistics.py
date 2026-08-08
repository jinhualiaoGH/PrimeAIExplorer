from dataclasses import replace

import pytest

from comparative_science import (
    CellMetricObservation,
    ComparativeStatisticsEngine,
    ComparativeStudyDefinition,
    ExperimentalMatrixBuilder,
    MetricDirection,
    ModelTargetRef,
    PairwiseOutcome,
    ReplicationPolicy,
    StudyAxis,
    StudyInputRef,
    StudyMetricSpec,
    compare_means,
    summarize,
)
from kernel.exceptions import ValidationError


def study():
    return ComparativeStudyDefinition(
        study_id="STUDY-J3",
        title="J3 statistics study",
        task_family="comparison",
        targets=(
            ModelTargetRef("a", "p", "a"),
            ModelTargetRef("b", "p", "b"),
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
            StudyAxis("window_size", (4, 8)),
        ),
        replication_policy=ReplicationPolicy(
            repetitions=2,
            minimum_successes=1,
        ),
    )


def observations(s, matrix):
    values = {
        ("a", 4, 1, "accuracy"): 0.80,
        ("a", 4, 2, "accuracy"): 0.90,
        ("a", 8, 1, "accuracy"): 0.85,
        ("a", 8, 2, "accuracy"): 0.95,

        ("b", 4, 1, "accuracy"): 0.70,
        ("b", 4, 2, "accuracy"): 0.80,
        ("b", 8, 1, "accuracy"): 0.75,
        ("b", 8, 2, "accuracy"): 0.85,

        ("a", 4, 1, "latency"): 2.0,
        ("a", 4, 2, "latency"): 2.2,
        ("a", 8, 1, "latency"): 2.4,
        ("a", 8, 2, "latency"): 2.6,

        ("b", 4, 1, "latency"): 1.5,
        ("b", 4, 2, "latency"): 1.7,
        ("b", 8, 1, "latency"): 1.9,
        ("b", 8, 2, "latency"): 2.1,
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
                    observation_id=(
                        f"OBS-{cell.cell_id}-{metric_id}"
                    ),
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


def test_observation():
    s = study()
    m = ExperimentalMatrixBuilder().build(s)
    cell = m.cells[0]
    value = CellMetricObservation(
        "O",
        s.study_id,
        s.study_sha256,
        m.matrix_id,
        m.matrix_sha256,
        cell.cell_id,
        cell.target.target_id,
        "accuracy",
        1.0,
        cell.repetition,
        cell.coordinate.to_dict(),
    )
    assert value.value == 1.0


def test_observation_rejects_nan():
    s = study()
    m = ExperimentalMatrixBuilder().build(s)
    cell = m.cells[0]
    with pytest.raises(ValidationError):
        CellMetricObservation(
            "O",
            s.study_id,
            s.study_sha256,
            m.matrix_id,
            m.matrix_sha256,
            cell.cell_id,
            cell.target.target_id,
            "accuracy",
            float("nan"),
            cell.repetition,
            cell.coordinate.to_dict(),
        )


def test_observation_identity_stable():
    s = study()
    m = ExperimentalMatrixBuilder().build(s)
    cell = m.cells[0]
    kwargs = dict(
        observation_id="O",
        study_id=s.study_id,
        study_sha256=s.study_sha256,
        matrix_id=m.matrix_id,
        matrix_sha256=m.matrix_sha256,
        cell_id=cell.cell_id,
        target_id=cell.target.target_id,
        metric_id="accuracy",
        value=1.0,
        repetition=cell.repetition,
        coordinate=cell.coordinate.to_dict(),
    )
    a = CellMetricObservation(**kwargs)
    b = CellMetricObservation(**kwargs)
    assert a.observation_sha256 == b.observation_sha256


def test_summarize():
    value = summarize((1.0, 2.0, 3.0))
    assert value.count == 3
    assert value.mean == 2.0
    assert value.median == 2.0
    assert value.minimum == 1.0
    assert value.maximum == 3.0


def test_summarize_empty_rejected():
    with pytest.raises(ValidationError):
        summarize(())


def test_summarize_singleton_variance_zero():
    assert summarize((2.0,)).variance == 0.0


def test_summarize_population_variance():
    assert summarize((1.0, 3.0)).variance == 1.0


def test_compare_higher_left_win():
    value = compare_means(
        left_target_id="a",
        right_target_id="b",
        metric_id="accuracy",
        direction=MetricDirection.HIGHER_IS_BETTER,
        left_mean=0.9,
        right_mean=0.8,
    )
    assert value.outcome == PairwiseOutcome.LEFT_WIN


def test_compare_higher_right_win():
    value = compare_means(
        left_target_id="a",
        right_target_id="b",
        metric_id="accuracy",
        direction=MetricDirection.HIGHER_IS_BETTER,
        left_mean=0.7,
        right_mean=0.8,
    )
    assert value.outcome == PairwiseOutcome.RIGHT_WIN


def test_compare_lower_left_win():
    value = compare_means(
        left_target_id="a",
        right_target_id="b",
        metric_id="latency",
        direction=MetricDirection.LOWER_IS_BETTER,
        left_mean=1.0,
        right_mean=2.0,
    )
    assert value.outcome == PairwiseOutcome.LEFT_WIN


def test_compare_tie():
    value = compare_means(
        left_target_id="a",
        right_target_id="b",
        metric_id="accuracy",
        direction=MetricDirection.HIGHER_IS_BETTER,
        left_mean=1.0,
        right_mean=1.0,
    )
    assert value.outcome == PairwiseOutcome.TIE


def test_compare_tolerance_tie():
    value = compare_means(
        left_target_id="a",
        right_target_id="b",
        metric_id="accuracy",
        direction=MetricDirection.HIGHER_IS_BETTER,
        left_mean=1.0,
        right_mean=0.999,
        tie_tolerance=0.01,
    )
    assert value.outcome == PairwiseOutcome.TIE


def test_compare_descriptive():
    value = compare_means(
        left_target_id="a",
        right_target_id="b",
        metric_id="entropy",
        direction=MetricDirection.DESCRIPTIVE,
        left_mean=1.0,
        right_mean=2.0,
    )
    assert value.outcome == PairwiseOutcome.DESCRIPTIVE


def test_compare_relative_difference():
    value = compare_means(
        left_target_id="a",
        right_target_id="b",
        metric_id="accuracy",
        direction=MetricDirection.HIGHER_IS_BETTER,
        left_mean=1.0,
        right_mean=0.5,
    )
    assert value.relative_difference == 1.0


def test_compare_zero_denominator():
    value = compare_means(
        left_target_id="a",
        right_target_id="b",
        metric_id="accuracy",
        direction=MetricDirection.HIGHER_IS_BETTER,
        left_mean=1.0,
        right_mean=0.0,
    )
    assert value.relative_difference is None


def test_compare_negative_tolerance_rejected():
    with pytest.raises(ValidationError):
        compare_means(
            left_target_id="a",
            right_target_id="b",
            metric_id="accuracy",
            direction=MetricDirection.HIGHER_IS_BETTER,
            left_mean=1.0,
            right_mean=0.0,
            tie_tolerance=-1.0,
        )


def test_build_report():
    s = study()
    m = ExperimentalMatrixBuilder().build(s)
    report = ComparativeStatisticsEngine().build_report(
        study=s,
        matrix=m,
        observations=observations(s, m),
    )
    assert report.observation_count == 16


def test_report_has_four_summaries():
    s = study()
    m = ExperimentalMatrixBuilder().build(s)
    report = ComparativeStatisticsEngine().build_report(
        study=s,
        matrix=m,
        observations=observations(s, m),
    )
    assert len(report.target_metric_summaries) == 4


def test_report_has_two_pairwise_comparisons():
    s = study()
    m = ExperimentalMatrixBuilder().build(s)
    report = ComparativeStatisticsEngine().build_report(
        study=s,
        matrix=m,
        observations=observations(s, m),
    )
    assert len(report.pairwise_comparisons) == 2


def test_accuracy_summary_mean_a():
    s = study()
    m = ExperimentalMatrixBuilder().build(s)
    report = ComparativeStatisticsEngine().build_report(
        study=s,
        matrix=m,
        observations=observations(s, m),
    )
    item = next(
        x for x in report.target_metric_summaries
        if x.target_id == "a" and x.metric_id == "accuracy"
    )
    assert item.summary.mean == pytest.approx(0.875)


def test_accuracy_summary_mean_b():
    s = study()
    m = ExperimentalMatrixBuilder().build(s)
    report = ComparativeStatisticsEngine().build_report(
        study=s,
        matrix=m,
        observations=observations(s, m),
    )
    item = next(
        x for x in report.target_metric_summaries
        if x.target_id == "b" and x.metric_id == "accuracy"
    )
    assert item.summary.mean == pytest.approx(0.775)


def test_accuracy_pair_outcome():
    s = study()
    m = ExperimentalMatrixBuilder().build(s)
    report = ComparativeStatisticsEngine().build_report(
        study=s,
        matrix=m,
        observations=observations(s, m),
    )
    item = next(
        x for x in report.pairwise_comparisons
        if x.metric_id == "accuracy"
    )
    assert item.outcome == PairwiseOutcome.LEFT_WIN


def test_latency_pair_outcome():
    s = study()
    m = ExperimentalMatrixBuilder().build(s)
    report = ComparativeStatisticsEngine().build_report(
        study=s,
        matrix=m,
        observations=observations(s, m),
    )
    item = next(
        x for x in report.pairwise_comparisons
        if x.metric_id == "latency"
    )
    assert item.outcome == PairwiseOutcome.RIGHT_WIN


def test_report_identity_stable():
    s = study()
    m = ExperimentalMatrixBuilder().build(s)
    obs = observations(s, m)
    engine = ComparativeStatisticsEngine()
    a = engine.build_report(study=s, matrix=m, observations=obs)
    b = engine.build_report(study=s, matrix=m, observations=tuple(reversed(obs)))
    assert a.report_sha256 == b.report_sha256


def test_report_id_stable():
    s = study()
    m = ExperimentalMatrixBuilder().build(s)
    obs = observations(s, m)
    engine = ComparativeStatisticsEngine()
    a = engine.build_report(study=s, matrix=m, observations=obs)
    b = engine.build_report(study=s, matrix=m, observations=tuple(reversed(obs)))
    assert a.report_id == b.report_id


def test_custom_report_id():
    s = study()
    m = ExperimentalMatrixBuilder().build(s)
    report = ComparativeStatisticsEngine().build_report(
        study=s,
        matrix=m,
        observations=observations(s, m),
        report_id="REPORT-CUSTOM",
    )
    assert report.report_id == "REPORT-CUSTOM"


def test_empty_observations_rejected():
    s = study()
    m = ExperimentalMatrixBuilder().build(s)
    with pytest.raises(ValidationError):
        ComparativeStatisticsEngine().build_report(
            study=s,
            matrix=m,
            observations=(),
        )


def test_wrong_matrix_study_rejected():
    s = study()
    m = ExperimentalMatrixBuilder().build(s)
    other = replace(s, title="other")
    with pytest.raises(ValidationError):
        ComparativeStatisticsEngine().build_report(
            study=other,
            matrix=m,
            observations=observations(s, m),
        )


def test_unknown_cell_rejected():
    s = study()
    m = ExperimentalMatrixBuilder().build(s)
    obs = list(observations(s, m))
    obs[0] = replace(obs[0], cell_id="UNKNOWN")
    with pytest.raises(ValidationError):
        ComparativeStatisticsEngine().build_report(
            study=s,
            matrix=m,
            observations=obs,
        )


def test_wrong_target_rejected():
    s = study()
    m = ExperimentalMatrixBuilder().build(s)
    obs = list(observations(s, m))
    obs[0] = replace(obs[0], target_id="wrong")
    with pytest.raises(ValidationError):
        ComparativeStatisticsEngine().build_report(
            study=s,
            matrix=m,
            observations=obs,
        )


def test_wrong_repetition_rejected():
    s = study()
    m = ExperimentalMatrixBuilder().build(s)
    obs = list(observations(s, m))
    obs[0] = replace(obs[0], repetition=99)
    with pytest.raises(ValidationError):
        ComparativeStatisticsEngine().build_report(
            study=s,
            matrix=m,
            observations=obs,
        )


def test_wrong_coordinate_rejected():
    s = study()
    m = ExperimentalMatrixBuilder().build(s)
    obs = list(observations(s, m))
    obs[0] = replace(obs[0], coordinate={"window_size": 999})
    with pytest.raises(ValidationError):
        ComparativeStatisticsEngine().build_report(
            study=s,
            matrix=m,
            observations=obs,
        )


def test_unknown_metric_rejected():
    s = study()
    m = ExperimentalMatrixBuilder().build(s)
    obs = list(observations(s, m))
    obs[0] = replace(obs[0], metric_id="unknown")
    with pytest.raises(ValidationError):
        ComparativeStatisticsEngine().build_report(
            study=s,
            matrix=m,
            observations=obs,
        )


def test_duplicate_observation_id_rejected():
    s = study()
    m = ExperimentalMatrixBuilder().build(s)
    obs = list(observations(s, m))
    obs[1] = replace(obs[1], observation_id=obs[0].observation_id)
    with pytest.raises(ValidationError):
        ComparativeStatisticsEngine().build_report(
            study=s,
            matrix=m,
            observations=obs,
        )


def test_duplicate_cell_metric_rejected():
    s = study()
    m = ExperimentalMatrixBuilder().build(s)
    obs = list(observations(s, m))
    obs.append(
        replace(
            obs[0],
            observation_id="EXTRA",
        )
    )
    with pytest.raises(ValidationError):
        ComparativeStatisticsEngine().build_report(
            study=s,
            matrix=m,
            observations=obs,
        )


def test_report_to_dict():
    s = study()
    m = ExperimentalMatrixBuilder().build(s)
    report = ComparativeStatisticsEngine().build_report(
        study=s,
        matrix=m,
        observations=observations(s, m),
    )
    payload = report.to_dict()
    assert payload["schema_version"] == "j3.0"
    assert len(payload["report_sha256"]) == 64


def test_summary_sha():
    value = summarize((1.0, 2.0))
    from comparative_science import TargetMetricSummary
    item = TargetMetricSummary(
        "a",
        "accuracy",
        MetricDirection.HIGHER_IS_BETTER,
        value,
    )
    assert len(item.summary_sha256) == 64


def test_comparison_sha():
    value = compare_means(
        left_target_id="a",
        right_target_id="b",
        metric_id="accuracy",
        direction=MetricDirection.HIGHER_IS_BETTER,
        left_mean=1.0,
        right_mean=0.5,
    )
    assert len(value.comparison_sha256) == 64


def test_value_change_changes_report():
    s = study()
    m = ExperimentalMatrixBuilder().build(s)
    obs = list(observations(s, m))
    engine = ComparativeStatisticsEngine()
    a = engine.build_report(study=s, matrix=m, observations=obs)
    obs[0] = replace(obs[0], value=0.1)
    b = engine.build_report(study=s, matrix=m, observations=obs)
    assert a.report_sha256 != b.report_sha256
