from dataclasses import replace

import pytest

from comparative_science import (
    ComparisonMode,
    ComparisonPolicy,
    ComparativeStudyDefinition,
    ComparativeStudyRegistry,
    MetricDirection,
    ModelTargetRef,
    ReplicationPolicy,
    StudyAxis,
    StudyInputRef,
    StudyMetricSpec,
)
from kernel.exceptions import ValidationError


def target(target_id="openai:gpt-test", provider="openai", model="gpt-test"):
    return ModelTargetRef(target_id, provider, model)


def input_ref(role="dataset", input_id="dataset-1", version="1"):
    return StudyInputRef(input_id, version, role)


def metric(metric_id="accuracy", direction=MetricDirection.HIGHER_IS_BETTER):
    return StudyMetricSpec(metric_id, direction)


def study(**overrides):
    values = dict(
        study_id="STUDY-001",
        title="Comparative model study",
        task_family="numerical_prediction",
        targets=(
            target(),
            target("deepseek:deepseek-test", "deepseek", "deepseek-test"),
        ),
        inputs=(
            input_ref(),
            input_ref("prompt_suite", "prompt-1", "1"),
        ),
        metrics=(
            metric(),
            metric("latency", MetricDirection.LOWER_IS_BETTER),
        ),
        axes=(
            StudyAxis("window_size", (4, 8, 16), ordered=True),
        ),
        replication_policy=ReplicationPolicy(5, 3),
        comparison_policy=ComparisonPolicy(),
        metadata={"program": "PrimeAIExplorer"},
    )
    values.update(overrides)
    return ComparativeStudyDefinition(**values)


def test_model_target():
    assert target().provider == "openai"


def test_model_target_metadata():
    assert replace(target(), metadata={"x": 1}).metadata == {"x": 1}


def test_model_target_requires_id():
    with pytest.raises(ValidationError):
        target(target_id="")


def test_input_ref():
    assert input_ref().role == "dataset"


def test_input_ref_requires_version():
    with pytest.raises(ValidationError):
        StudyInputRef("x", "", "dataset")


def test_axis():
    value = StudyAxis("temperature", (0.0, 0.5, 1.0))
    assert len(value.values) == 3


def test_axis_empty_rejected():
    with pytest.raises(ValidationError):
        StudyAxis("x", ())


def test_axis_duplicate_rejected():
    with pytest.raises(ValidationError):
        StudyAxis("x", (1, 1))


def test_axis_structured_duplicate_rejected():
    with pytest.raises(ValidationError):
        StudyAxis("x", ({"a": 1}, {"a": 1}))


def test_metric_direction_string():
    value = StudyMetricSpec("accuracy", "higher_is_better")
    assert value.direction == MetricDirection.HIGHER_IS_BETTER


def test_metric_bad_direction():
    with pytest.raises(ValidationError):
        StudyMetricSpec("accuracy", "bad")


def test_replication_policy():
    assert ReplicationPolicy(5, 3).minimum_successes == 3


def test_replication_repetitions_positive():
    with pytest.raises(ValidationError):
        ReplicationPolicy(0, 1)


def test_replication_minimum_positive():
    with pytest.raises(ValidationError):
        ReplicationPolicy(5, 0)


def test_replication_minimum_not_above_repetitions():
    with pytest.raises(ValidationError):
        ReplicationPolicy(2, 3)


def test_all_pairs_policy():
    assert ComparisonPolicy().mode == ComparisonMode.ALL_PAIRS


def test_baseline_policy():
    value = ComparisonPolicy(
        ComparisonMode.BASELINE,
        baseline_target_id="a",
    )
    assert value.baseline_target_id == "a"


def test_baseline_requires_target():
    with pytest.raises(ValidationError):
        ComparisonPolicy(ComparisonMode.BASELINE)


def test_baseline_id_not_allowed_for_all_pairs():
    with pytest.raises(ValidationError):
        ComparisonPolicy(
            ComparisonMode.ALL_PAIRS,
            baseline_target_id="a",
        )


def test_custom_policy():
    value = ComparisonPolicy(
        ComparisonMode.CUSTOM,
        custom_pairs=(("a", "b"),),
    )
    assert value.custom_pairs == (("a", "b"),)


def test_custom_requires_pairs():
    with pytest.raises(ValidationError):
        ComparisonPolicy(ComparisonMode.CUSTOM)


def test_custom_pair_self_rejected():
    with pytest.raises(ValidationError):
        ComparisonPolicy(
            ComparisonMode.CUSTOM,
            custom_pairs=(("a", "a"),),
        )


def test_custom_pair_duplicate_rejected():
    with pytest.raises(ValidationError):
        ComparisonPolicy(
            ComparisonMode.CUSTOM,
            custom_pairs=(("a", "b"), ("a", "b")),
        )


def test_study():
    assert study().study_id == "STUDY-001"


def test_study_requires_two_targets():
    with pytest.raises(ValidationError):
        study(targets=(target(),))


def test_study_duplicate_target_ids():
    with pytest.raises(ValidationError):
        study(targets=(target(), target()))


def test_study_requires_inputs():
    with pytest.raises(ValidationError):
        study(inputs=())


def test_study_requires_metrics():
    with pytest.raises(ValidationError):
        study(metrics=())


def test_study_duplicate_metric_ids():
    with pytest.raises(ValidationError):
        study(metrics=(metric(), metric()))


def test_study_duplicate_axis_ids():
    with pytest.raises(ValidationError):
        study(
            axes=(
                StudyAxis("x", (1, 2)),
                StudyAxis("x", (3, 4)),
            )
        )


def test_study_baseline_must_reference_target():
    with pytest.raises(ValidationError):
        study(
            comparison_policy=ComparisonPolicy(
                ComparisonMode.BASELINE,
                baseline_target_id="missing",
            )
        )


def test_study_custom_pairs_must_reference_targets():
    with pytest.raises(ValidationError):
        study(
            comparison_policy=ComparisonPolicy(
                ComparisonMode.CUSTOM,
                custom_pairs=(("openai:gpt-test", "missing"),),
            )
        )


def test_study_identity_stable():
    assert study().study_sha256 == study().study_sha256


def test_study_order_normalized_targets():
    a = study()
    b = study(targets=tuple(reversed(a.targets)))
    assert a.study_sha256 == b.study_sha256


def test_study_order_normalized_metrics():
    a = study()
    b = study(metrics=tuple(reversed(a.metrics)))
    assert a.study_sha256 == b.study_sha256


def test_study_order_normalized_axes():
    a = study(
        axes=(
            StudyAxis("b", (1, 2)),
            StudyAxis("a", (1, 2)),
        )
    )
    b = study(
        axes=(
            StudyAxis("a", (1, 2)),
            StudyAxis("b", (1, 2)),
        )
    )
    assert a.study_sha256 == b.study_sha256


def test_study_change_target_changes_identity():
    a = study()
    b = study(
        targets=(
            target(),
            target("anthropic:claude-test", "anthropic", "claude-test"),
        )
    )
    assert a.study_sha256 != b.study_sha256


def test_study_change_axis_changes_identity():
    a = study()
    b = study(
        axes=(StudyAxis("window_size", (4, 8, 32), ordered=True),)
    )
    assert a.study_sha256 != b.study_sha256


def test_study_to_dict():
    payload = study().to_dict()
    assert payload["schema_version"] == "j1.0"
    assert len(payload["study_sha256"]) == 64


def test_registry_register():
    registry = ComparativeStudyRegistry()
    assert registry.register(study()) is True


def test_registry_idempotent():
    registry = ComparativeStudyRegistry()
    assert registry.register(study()) is True
    assert registry.register(study()) is False


def test_registry_conflict():
    registry = ComparativeStudyRegistry()
    registry.register(study())
    with pytest.raises(ValidationError):
        registry.register(
            study(title="Different title")
        )


def test_registry_get():
    registry = ComparativeStudyRegistry()
    registry.register(study())
    assert registry.get("STUDY-001").title == "Comparative model study"


def test_registry_missing():
    with pytest.raises(KeyError):
        ComparativeStudyRegistry().get("missing")


def test_registry_list_sorted():
    registry = ComparativeStudyRegistry()
    registry.register(study(study_id="STUDY-002"))
    registry.register(study(study_id="STUDY-001"))
    assert [x.study_id for x in registry.list()] == [
        "STUDY-001",
        "STUDY-002",
    ]


def test_registry_register_many():
    registry = ComparativeStudyRegistry()
    result = registry.register_many(
        (
            study(study_id="STUDY-001"),
            study(study_id="STUDY-002"),
        )
    )
    assert result == (True, True)


def test_registry_contains():
    registry = ComparativeStudyRegistry()
    registry.register(study())
    assert registry.contains("STUDY-001")
