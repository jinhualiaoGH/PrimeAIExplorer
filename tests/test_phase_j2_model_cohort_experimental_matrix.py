from dataclasses import replace

import pytest

from comparative_science import (
    ComparisonMode,
    ComparisonPolicy,
    ComparativeStudyDefinition,
    ExperimentalMatrixBuilder,
    ExperimentalMatrixManifest,
    MatrixCoordinate,
    MetricDirection,
    ModelCohort,
    ModelTargetRef,
    ReplicationPolicy,
    StudyAxis,
    StudyInputRef,
    StudyMetricSpec,
    cohort_from_targets,
)
from kernel.exceptions import ValidationError


def target(target_id="openai:gpt-test", provider="openai", model="gpt-test"):
    return ModelTargetRef(target_id, provider, model)


def study(
    *,
    targets=None,
    axes=None,
    repetitions=2,
    comparison_policy=None,
):
    return ComparativeStudyDefinition(
        study_id="STUDY-J2",
        title="J2 matrix study",
        task_family="numerical_prediction",
        targets=tuple(
            targets
            if targets is not None
            else (
                target(),
                target("deepseek:deepseek-test", "deepseek", "deepseek-test"),
            )
        ),
        inputs=(
            StudyInputRef("dataset-1", "1", "dataset"),
            StudyInputRef("prompt-1", "1", "prompt_suite"),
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
        axes=tuple(
            axes
            if axes is not None
            else (
                StudyAxis("window_size", (4, 8), ordered=True),
            )
        ),
        replication_policy=ReplicationPolicy(
            repetitions=repetitions,
            minimum_successes=1,
        ),
        comparison_policy=(
            comparison_policy
            if comparison_policy is not None
            else ComparisonPolicy()
        ),
    )


def test_cohort():
    value = ModelCohort(
        "COHORT-1",
        (
            target(),
            target("deepseek:d", "deepseek", "d"),
        ),
    )
    assert len(value.targets) == 2


def test_cohort_requires_two_targets():
    with pytest.raises(ValidationError):
        ModelCohort("COHORT", (target(),))


def test_cohort_duplicate_target_ids():
    with pytest.raises(ValidationError):
        ModelCohort("COHORT", (target(), target()))


def test_cohort_target_order_normalized():
    a = cohort_from_targets(
        "COHORT",
        (
            target("b", "p", "b"),
            target("a", "p", "a"),
        ),
    )
    b = cohort_from_targets(
        "COHORT",
        (
            target("a", "p", "a"),
            target("b", "p", "b"),
        ),
    )
    assert a.cohort_sha256 == b.cohort_sha256


def test_cohort_to_dict():
    value = cohort_from_targets(
        "COHORT",
        (
            target(),
            target("deepseek:d", "deepseek", "d"),
        ),
    )
    assert value.to_dict()["schema_version"] == "j2.0"


def test_coordinate_empty_allowed():
    value = MatrixCoordinate({})
    assert value.to_dict() == {}


def test_coordinate_sha_stable():
    a = MatrixCoordinate({"b": 2, "a": 1})
    b = MatrixCoordinate({"a": 1, "b": 2})
    assert a.coordinate_sha256 == b.coordinate_sha256


def test_build_matrix():
    matrix = ExperimentalMatrixBuilder().build(study())
    assert matrix.cell_count == 8


def test_no_axes_matrix():
    matrix = ExperimentalMatrixBuilder().build(
        study(axes=())
    )
    assert matrix.cell_count == 4


def test_one_axis_cell_count():
    matrix = ExperimentalMatrixBuilder().build(
        study(
            axes=(StudyAxis("x", (1, 2, 3)),),
            repetitions=2,
        )
    )
    assert matrix.cell_count == 12


def test_two_axes_cell_count():
    matrix = ExperimentalMatrixBuilder().build(
        study(
            axes=(
                StudyAxis("x", (1, 2)),
                StudyAxis("y", ("a", "b", "c")),
            ),
            repetitions=3,
        )
    )
    assert matrix.cell_count == 36


def test_three_targets_cell_count():
    matrix = ExperimentalMatrixBuilder().build(
        study(
            targets=(
                target("a", "p", "a"),
                target("b", "p", "b"),
                target("c", "p", "c"),
            ),
            repetitions=2,
        )
    )
    assert matrix.cell_count == 12


def test_repetition_numbers():
    matrix = ExperimentalMatrixBuilder().build(study(repetitions=3))
    assert set(cell.repetition for cell in matrix.cells) == {1, 2, 3}


def test_cell_study_identity():
    s = study()
    matrix = ExperimentalMatrixBuilder().build(s)
    assert all(cell.study_sha256 == s.study_sha256 for cell in matrix.cells)


def test_cell_target_identity():
    matrix = ExperimentalMatrixBuilder().build(study())
    assert set(cell.target.target_id for cell in matrix.cells) == {
        "openai:gpt-test",
        "deepseek:deepseek-test",
    }


def test_cell_inputs_preserved():
    matrix = ExperimentalMatrixBuilder().build(study())
    assert all(len(cell.input_keys) == 2 for cell in matrix.cells)


def test_cell_metrics_preserved():
    matrix = ExperimentalMatrixBuilder().build(study())
    assert all(cell.metric_ids == ("accuracy", "latency") for cell in matrix.cells)


def test_cell_ids_unique():
    matrix = ExperimentalMatrixBuilder().build(study())
    ids = [cell.cell_id for cell in matrix.cells]
    assert len(ids) == len(set(ids))


def test_cell_sha_unique():
    matrix = ExperimentalMatrixBuilder().build(study())
    values = [cell.cell_sha256 for cell in matrix.cells]
    assert len(values) == len(set(values))


def test_matrix_id_stable():
    a = ExperimentalMatrixBuilder().build(study())
    b = ExperimentalMatrixBuilder().build(study())
    assert a.matrix_id == b.matrix_id


def test_matrix_sha_stable():
    a = ExperimentalMatrixBuilder().build(study())
    b = ExperimentalMatrixBuilder().build(study())
    assert a.matrix_sha256 == b.matrix_sha256


def test_target_order_does_not_change_matrix():
    s = study()
    reversed_targets = tuple(reversed(s.targets))
    bstudy = study(targets=reversed_targets)
    a = ExperimentalMatrixBuilder().build(s)
    b = ExperimentalMatrixBuilder().build(bstudy)
    assert a.matrix_sha256 == b.matrix_sha256


def test_axis_definition_order_does_not_change_matrix():
    axes_a = (
        StudyAxis("b", (1, 2)),
        StudyAxis("a", ("x", "y")),
    )
    axes_b = tuple(reversed(axes_a))
    a = ExperimentalMatrixBuilder().build(study(axes=axes_a))
    b = ExperimentalMatrixBuilder().build(study(axes=axes_b))
    assert a.matrix_sha256 == b.matrix_sha256


def test_axis_value_change_changes_matrix():
    a = ExperimentalMatrixBuilder().build(
        study(axes=(StudyAxis("x", (1, 2)),))
    )
    b = ExperimentalMatrixBuilder().build(
        study(axes=(StudyAxis("x", (1, 3)),))
    )
    assert a.matrix_sha256 != b.matrix_sha256


def test_repetition_change_changes_matrix():
    a = ExperimentalMatrixBuilder().build(study(repetitions=2))
    b = ExperimentalMatrixBuilder().build(study(repetitions=3))
    assert a.matrix_sha256 != b.matrix_sha256


def test_all_pairs_two_targets():
    matrix = ExperimentalMatrixBuilder().build(study())
    assert matrix.comparison_pair_count == 1


def test_all_pairs_three_targets():
    matrix = ExperimentalMatrixBuilder().build(
        study(
            targets=(
                target("a", "p", "a"),
                target("b", "p", "b"),
                target("c", "p", "c"),
            )
        )
    )
    assert matrix.comparison_pair_count == 3


def test_baseline_pairs():
    matrix = ExperimentalMatrixBuilder().build(
        study(
            targets=(
                target("a", "p", "a"),
                target("b", "p", "b"),
                target("c", "p", "c"),
            ),
            comparison_policy=ComparisonPolicy(
                ComparisonMode.BASELINE,
                baseline_target_id="a",
            ),
        )
    )
    assert [(p.left_target_id, p.right_target_id) for p in matrix.comparison_pairs] == [
        ("a", "b"),
        ("a", "c"),
    ]


def test_custom_pairs():
    matrix = ExperimentalMatrixBuilder().build(
        study(
            targets=(
                target("a", "p", "a"),
                target("b", "p", "b"),
                target("c", "p", "c"),
            ),
            comparison_policy=ComparisonPolicy(
                ComparisonMode.CUSTOM,
                custom_pairs=(("a", "c"),),
            ),
        )
    )
    assert matrix.comparison_pair_count == 1


def test_custom_matrix_id():
    matrix = ExperimentalMatrixBuilder().build(
        study(),
        matrix_id="MATRIX-CUSTOM",
    )
    assert matrix.matrix_id == "MATRIX-CUSTOM"


def test_blank_custom_matrix_id_uses_generated():
    matrix = ExperimentalMatrixBuilder().build(
        study(),
        matrix_id="   ",
    )
    assert matrix.matrix_id.startswith("MATRIX-")


def test_matrix_to_dict():
    payload = ExperimentalMatrixBuilder().build(study()).to_dict()
    assert payload["schema_version"] == "j2.0"
    assert len(payload["matrix_sha256"]) == 64


def test_manifest():
    matrix = ExperimentalMatrixBuilder().build(study())
    manifest = ExperimentalMatrixManifest.from_matrix(matrix)
    assert manifest.matrix_sha256 == matrix.matrix_sha256


def test_manifest_sha_stable():
    matrix = ExperimentalMatrixBuilder().build(study())
    a = ExperimentalMatrixManifest.from_matrix(matrix)
    b = ExperimentalMatrixManifest.from_matrix(matrix)
    assert a.manifest_sha256 == b.manifest_sha256


def test_manifest_to_dict():
    matrix = ExperimentalMatrixBuilder().build(study())
    payload = ExperimentalMatrixManifest.from_matrix(matrix).to_dict()
    assert payload["schema_version"] == "j2.0"


def test_manifest_bad_type():
    with pytest.raises(ValidationError):
        ExperimentalMatrixManifest.from_matrix("bad")


def test_matrix_axis_ids():
    matrix = ExperimentalMatrixBuilder().build(
        study(
            axes=(
                StudyAxis("b", (1, 2)),
                StudyAxis("a", (1, 2)),
            )
        )
    )
    assert matrix.axis_ids == ("a", "b")


def test_matrix_target_ids():
    matrix = ExperimentalMatrixBuilder().build(study())
    assert matrix.target_ids == (
        "deepseek:deepseek-test",
        "openai:gpt-test",
    )


def test_coordinate_contents():
    matrix = ExperimentalMatrixBuilder().build(study())
    values = {
        tuple(sorted(cell.coordinate.to_dict().items()))
        for cell in matrix.cells
    }
    assert values == {
        (("window_size", 4),),
        (("window_size", 8),),
    }


def test_each_target_gets_all_coordinates():
    matrix = ExperimentalMatrixBuilder().build(study())
    by_target = {}
    for cell in matrix.cells:
        by_target.setdefault(cell.target.target_id, set()).add(
            tuple(sorted(cell.coordinate.to_dict().items()))
        )
    assert all(len(values) == 2 for values in by_target.values())


def test_each_coordinate_gets_all_repetitions():
    matrix = ExperimentalMatrixBuilder().build(study(repetitions=3))
    by_coordinate = {}
    for cell in matrix.cells:
        key = (
            cell.target.target_id,
            tuple(sorted(cell.coordinate.to_dict().items())),
        )
        by_coordinate.setdefault(key, set()).add(cell.repetition)
    assert all(values == {1, 2, 3} for values in by_coordinate.values())


def test_matrix_builder_rejects_bad_study():
    with pytest.raises(ValidationError):
        ExperimentalMatrixBuilder().build("bad")


def test_study_change_changes_cell_ids():
    a = ExperimentalMatrixBuilder().build(study())
    b = ExperimentalMatrixBuilder().build(
        study(
            axes=(StudyAxis("window_size", (4, 16), ordered=True),)
        )
    )
    assert {c.cell_id for c in a.cells} != {c.cell_id for c in b.cells}


def test_cell_metadata_contains_task_family():
    matrix = ExperimentalMatrixBuilder().build(study())
    assert all(
        cell.metadata["task_family"] == "numerical_prediction"
        for cell in matrix.cells
    )


def test_matrix_comparison_pairs_deterministic():
    s = study(
        targets=(
            target("c", "p", "c"),
            target("a", "p", "a"),
            target("b", "p", "b"),
        )
    )
    a = ExperimentalMatrixBuilder().build(s)
    b = ExperimentalMatrixBuilder().build(s)
    assert a.comparison_pairs == b.comparison_pairs


def test_cohort_change_changes_identity():
    a = cohort_from_targets(
        "COHORT",
        (
            target("a", "p", "a"),
            target("b", "p", "b"),
        ),
    )
    b = cohort_from_targets(
        "COHORT",
        (
            target("a", "p", "a"),
            target("c", "p", "c"),
        ),
    )
    assert a.cohort_sha256 != b.cohort_sha256
