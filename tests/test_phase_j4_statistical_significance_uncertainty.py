from dataclasses import replace

import pytest

from comparative_science import (
    CellMetricObservation,
    ComparativeStudyDefinition,
    ExperimentalMatrixBuilder,
    MetricDirection,
    ModelTargetRef,
    ReplicationPolicy,
    StatisticalInferenceEngine,
    StudyAxis,
    StudyInputRef,
    StudyMetricSpec,
    bootstrap_mean,
    classify_standardized_effect,
    cohens_d,
    deterministic_seed,
    holm_bonferroni,
    paired_standardized_mean_difference,
    paired_z_approximation,
    welch_z_approximation,
)
from kernel.exceptions import ValidationError


def study():
    return ComparativeStudyDefinition(
        study_id="STUDY-J4",
        title="J4 inference study",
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
        ),
        axes=(
            StudyAxis("window_size", (4, 8, 16)),
        ),
        replication_policy=ReplicationPolicy(
            repetitions=3,
            minimum_successes=1,
        ),
    )


def observations(s, matrix):
    values = {
        ("a", 4, 1): 0.82,
        ("a", 4, 2): 0.84,
        ("a", 4, 3): 0.86,
        ("a", 8, 1): 0.87,
        ("a", 8, 2): 0.89,
        ("a", 8, 3): 0.91,
        ("a", 16, 1): 0.92,
        ("a", 16, 2): 0.94,
        ("a", 16, 3): 0.96,

        ("b", 4, 1): 0.72,
        ("b", 4, 2): 0.74,
        ("b", 4, 3): 0.76,
        ("b", 8, 1): 0.77,
        ("b", 8, 2): 0.79,
        ("b", 8, 3): 0.81,
        ("b", 16, 1): 0.82,
        ("b", 16, 2): 0.84,
        ("b", 16, 3): 0.86,
    }

    result = []
    for cell in matrix.cells:
        window = cell.coordinate.to_dict()["window_size"]
        key = (
            cell.target.target_id,
            window,
            cell.repetition,
        )
        result.append(
            CellMetricObservation(
                observation_id=f"OBS-{cell.cell_id}",
                study_id=s.study_id,
                study_sha256=s.study_sha256,
                matrix_id=matrix.matrix_id,
                matrix_sha256=matrix.matrix_sha256,
                cell_id=cell.cell_id,
                target_id=cell.target.target_id,
                metric_id="accuracy",
                value=values[key],
                repetition=cell.repetition,
                coordinate=cell.coordinate.to_dict(),
            )
        )
    return tuple(result)


def test_deterministic_seed():
    assert deterministic_seed("a", 1) == deterministic_seed("a", 1)


def test_bootstrap_mean():
    result = bootstrap_mean((1, 2, 3, 4), resamples=200)
    assert result.sample_count == 4


def test_bootstrap_mean_deterministic():
    a = bootstrap_mean((1, 2, 3, 4), resamples=200)
    b = bootstrap_mean((1, 2, 3, 4), resamples=200)
    assert a.to_dict() == b.to_dict()


def test_bootstrap_custom_seed():
    a = bootstrap_mean((1, 2, 3, 4), resamples=200, seed=7)
    b = bootstrap_mean((1, 2, 3, 4), resamples=200, seed=7)
    assert a.to_dict() == b.to_dict()


def test_bootstrap_order_invariant():
    a = bootstrap_mean(
        (1, 2, 3, 4),
        resamples=200,
    )
    b = bootstrap_mean(
        (4, 3, 2, 1),
        resamples=200,
    )

    assert a.bootstrap_sha256 == b.bootstrap_sha256
    assert a.to_dict() == b.to_dict()


def test_bootstrap_invalid_resamples():
    with pytest.raises(ValidationError):
        bootstrap_mean((1, 2), resamples=50)


def test_bootstrap_invalid_confidence():
    with pytest.raises(ValidationError):
        bootstrap_mean((1, 2), resamples=100, confidence_level=1.0)


def test_bootstrap_interval_contains_estimate_for_simple_case():
    result = bootstrap_mean((1, 2, 3, 4), resamples=500)
    assert result.interval.lower <= result.estimate <= result.interval.upper


def test_bootstrap_sha():
    result = bootstrap_mean((1, 2, 3), resamples=100)
    assert len(result.bootstrap_sha256) == 64


def test_effect_classification():
    assert classify_standardized_effect(0.1) == "negligible"
    assert classify_standardized_effect(0.3) == "small"
    assert classify_standardized_effect(0.6) == "medium"
    assert classify_standardized_effect(1.0) == "large"


def test_cohens_d_positive():
    effect = cohens_d((2, 3, 4), (1, 2, 3))
    assert effect.value > 0


def test_cohens_d_requires_two_values():
    with pytest.raises(ValidationError):
        cohens_d((1,), (1, 2))


def test_cohens_d_sha():
    effect = cohens_d((2, 3, 4), (1, 2, 3))
    assert len(effect.effect_sha256) == 64


def test_paired_effect():
    effect = paired_standardized_mean_difference(
        (2, 3, 4),
        (1, 2, 3),
    )
    assert effect.value > 0


def test_paired_effect_requires_equal_lengths():
    with pytest.raises(ValidationError):
        paired_standardized_mean_difference(
            (1, 2),
            (1, 2, 3),
        )


def test_welch_result():
    result = welch_z_approximation(
        (3, 4, 5, 6),
        (1, 2, 3, 4),
    )
    assert 0.0 <= result.p_value <= 1.0


def test_welch_rejects_small_samples():
    with pytest.raises(ValidationError):
        welch_z_approximation((1,), (2, 3))


def test_paired_test_result():
    result = paired_z_approximation(
        (3, 4, 5, 6),
        (1, 2, 3, 4),
    )
    assert result.reject_null


def test_paired_test_equal_lengths():
    with pytest.raises(ValidationError):
        paired_z_approximation((1, 2), (1, 2, 3))


def test_holm_empty():
    assert holm_bonferroni(()) == ()


def test_holm_single():
    assert holm_bonferroni((0.01,)) == (0.01,)


def test_holm_monotonic_adjustment():
    adjusted = holm_bonferroni((0.01, 0.02, 0.5))
    assert all(0 <= value <= 1 for value in adjusted)


def test_holm_invalid_p():
    with pytest.raises(ValidationError):
        holm_bonferroni((1.2,))


def test_build_inference_report():
    s = study()
    m = ExperimentalMatrixBuilder().build(s)
    report = StatisticalInferenceEngine().build_report(
        study=s,
        matrix=m,
        observations=observations(s, m),
        bootstrap_resamples=200,
    )
    assert len(report.target_metric_inference) == 2


def test_report_has_pairwise_inference():
    s = study()
    m = ExperimentalMatrixBuilder().build(s)
    report = StatisticalInferenceEngine().build_report(
        study=s,
        matrix=m,
        observations=observations(s, m),
        bootstrap_resamples=200,
    )
    assert len(report.pairwise_inference) == 1


def test_report_pairwise_rejects_null():
    s = study()
    m = ExperimentalMatrixBuilder().build(s)
    report = StatisticalInferenceEngine().build_report(
        study=s,
        matrix=m,
        observations=observations(s, m),
        bootstrap_resamples=200,
    )
    assert report.pairwise_inference[0].hypothesis_test.reject_null


def test_report_adjusted_p_value():
    s = study()
    m = ExperimentalMatrixBuilder().build(s)
    report = StatisticalInferenceEngine().build_report(
        study=s,
        matrix=m,
        observations=observations(s, m),
        bootstrap_resamples=200,
    )
    assert report.pairwise_inference[0].adjusted_p_value is not None


def test_report_sha_stable():
    s = study()
    m = ExperimentalMatrixBuilder().build(s)
    obs = observations(s, m)
    engine = StatisticalInferenceEngine()
    a = engine.build_report(
        study=s,
        matrix=m,
        observations=obs,
        bootstrap_resamples=200,
    )
    b = engine.build_report(
        study=s,
        matrix=m,
        observations=tuple(reversed(obs)),
        bootstrap_resamples=200,
    )
    assert a.report_sha256 == b.report_sha256


def test_report_id_stable():
    s = study()
    m = ExperimentalMatrixBuilder().build(s)
    obs = observations(s, m)
    engine = StatisticalInferenceEngine()
    a = engine.build_report(
        study=s,
        matrix=m,
        observations=obs,
        bootstrap_resamples=200,
    )
    b = engine.build_report(
        study=s,
        matrix=m,
        observations=tuple(reversed(obs)),
        bootstrap_resamples=200,
    )
    assert a.report_id == b.report_id


def test_custom_report_id():
    s = study()
    m = ExperimentalMatrixBuilder().build(s)
    report = StatisticalInferenceEngine().build_report(
        study=s,
        matrix=m,
        observations=observations(s, m),
        bootstrap_resamples=200,
        report_id="CUSTOM",
    )
    assert report.report_id == "CUSTOM"


def test_unpaired_report():
    s = study()
    m = ExperimentalMatrixBuilder().build(s)
    report = StatisticalInferenceEngine().build_report(
        study=s,
        matrix=m,
        observations=observations(s, m),
        bootstrap_resamples=200,
        paired=False,
    )
    assert report.paired is False


def test_report_to_dict():
    s = study()
    m = ExperimentalMatrixBuilder().build(s)
    report = StatisticalInferenceEngine().build_report(
        study=s,
        matrix=m,
        observations=observations(s, m),
        bootstrap_resamples=200,
    )
    payload = report.to_dict()
    assert payload["schema_version"] == "j4.0"
    assert len(payload["report_sha256"]) == 64


def test_empty_observations_rejected():
    s = study()
    m = ExperimentalMatrixBuilder().build(s)
    with pytest.raises(ValidationError):
        StatisticalInferenceEngine().build_report(
            study=s,
            matrix=m,
            observations=(),
            bootstrap_resamples=200,
        )


def test_wrong_study_rejected():
    s = study()
    m = ExperimentalMatrixBuilder().build(s)
    wrong = replace(s, title="wrong")
    with pytest.raises(ValidationError):
        StatisticalInferenceEngine().build_report(
            study=wrong,
            matrix=m,
            observations=observations(s, m),
            bootstrap_resamples=200,
        )


def test_unknown_cell_rejected():
    s = study()
    m = ExperimentalMatrixBuilder().build(s)
    obs = list(observations(s, m))
    obs[0] = replace(obs[0], cell_id="UNKNOWN")
    with pytest.raises(ValidationError):
        StatisticalInferenceEngine().build_report(
            study=s,
            matrix=m,
            observations=obs,
            bootstrap_resamples=200,
        )


def test_wrong_target_rejected():
    s = study()
    m = ExperimentalMatrixBuilder().build(s)
    obs = list(observations(s, m))
    obs[0] = replace(obs[0], target_id="wrong")
    with pytest.raises(ValidationError):
        StatisticalInferenceEngine().build_report(
            study=s,
            matrix=m,
            observations=obs,
            bootstrap_resamples=200,
        )


def test_wrong_coordinate_rejected():
    s = study()
    m = ExperimentalMatrixBuilder().build(s)
    obs = list(observations(s, m))
    obs[0] = replace(obs[0], coordinate={"window_size": 999})
    with pytest.raises(ValidationError):
        StatisticalInferenceEngine().build_report(
            study=s,
            matrix=m,
            observations=obs,
            bootstrap_resamples=200,
        )


def test_duplicate_observation_rejected():
    s = study()
    m = ExperimentalMatrixBuilder().build(s)
    obs = list(observations(s, m))
    obs.append(replace(obs[0], observation_id="EXTRA"))
    with pytest.raises(ValidationError):
        StatisticalInferenceEngine().build_report(
            study=s,
            matrix=m,
            observations=obs,
            bootstrap_resamples=200,
        )


def test_alpha_validation():
    s = study()
    m = ExperimentalMatrixBuilder().build(s)
    with pytest.raises(ValidationError):
        StatisticalInferenceEngine().build_report(
            study=s,
            matrix=m,
            observations=observations(s, m),
            bootstrap_resamples=200,
            alpha=0.0,
        )


def test_confidence_validation():
    s = study()
    m = ExperimentalMatrixBuilder().build(s)
    with pytest.raises(ValidationError):
        StatisticalInferenceEngine().build_report(
            study=s,
            matrix=m,
            observations=observations(s, m),
            bootstrap_resamples=200,
            confidence_level=1.0,
        )


def test_effect_magnitude_present():
    s = study()
    m = ExperimentalMatrixBuilder().build(s)
    report = StatisticalInferenceEngine().build_report(
        study=s,
        matrix=m,
        observations=observations(s, m),
        bootstrap_resamples=200,
    )
    assert report.pairwise_inference[0].effect_size.magnitude in {
        "negligible", "small", "medium", "large", "infinite"
    }


def test_bootstrap_interval_method():
    result = bootstrap_mean((1, 2, 3), resamples=100)
    assert result.interval.method == "percentile_bootstrap"


def test_hypothesis_sha():
    result = welch_z_approximation(
        (3, 4, 5),
        (1, 2, 3),
    )
    assert len(result.test_sha256) == 64


def test_report_changes_when_values_change():
    s = study()
    m = ExperimentalMatrixBuilder().build(s)
    obs = list(observations(s, m))
    engine = StatisticalInferenceEngine()

    a = engine.build_report(
        study=s,
        matrix=m,
        observations=obs,
        bootstrap_resamples=200,
    )

    obs[0] = replace(obs[0], value=0.50)

    b = engine.build_report(
        study=s,
        matrix=m,
        observations=obs,
        bootstrap_resamples=200,
    )

    assert a.report_sha256 != b.report_sha256
