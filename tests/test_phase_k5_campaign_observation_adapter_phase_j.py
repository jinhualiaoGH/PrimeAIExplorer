from dataclasses import replace

import pytest

from comparative_science import (
    ComparativeStudyDefinition,
    ExperimentalMatrixBuilder,
    MetricDirection,
    ModelTargetRef,
    ReplicationPolicy,
    StudyInputRef,
    StudyMetricSpec,
)
from kernel.exceptions import ValidationError
from scientific_campaign import (
    AttemptStatus,
    AutomatedExecutionCoordinator,
    CampaignExecutionPolicy,
    CampaignInputBinding,
    CampaignMaterializer,
    CampaignObservationAdapter,
    CampaignTargetBinding,
    DispatchResult,
    ExecutionBudget,
    ObservationMetricValue,
    ScientificCampaignDefinition,
    ScientificCampaignPlanner,
    StudyBinding,
    state_from_execution_report,
    validate_k5_provenance,
)


def study():
    return ComparativeStudyDefinition(
        study_id="STUDY-K5",
        title="K5 study",
        task_family="observation_bridge",
        targets=(
            ModelTargetRef(
                "target:a",
                "provider-a",
                "model-a",
            ),
            ModelTargetRef(
                "target:b",
                "provider-b",
                "model-b",
            ),
        ),
        inputs=(
            StudyInputRef(
                "input:a",
                "1",
                "dataset",
            ),
            StudyInputRef(
                "input:b",
                "1",
                "dataset",
            ),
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
            repetitions=1,
            minimum_successes=1,
        ),
    )


def campaign_for(s):
    return ScientificCampaignDefinition(
        campaign_id="CAMPAIGN-K5",
        title="K5 campaign",
        study=StudyBinding(
            s.study_id,
            s.study_sha256,
        ),
        inputs=(
            CampaignInputBinding(
                "input:a",
                "1",
                "dataset",
            ),
            CampaignInputBinding(
                "input:b",
                "1",
                "dataset",
            ),
        ),
        targets=(
            CampaignTargetBinding(
                "target:a",
                "provider-a",
                "model-a",
            ),
            CampaignTargetBinding(
                "target:b",
                "provider-b",
                "model-b",
            ),
        ),
        budget=ExecutionBudget(
            max_runs=10,
        ),
        execution_policy=CampaignExecutionPolicy(
            deterministic_order=False,
            concurrency=2,
        ),
    )


def graph_for(c):
    plan = ScientificCampaignPlanner().build_plan(c)
    return CampaignMaterializer().materialize(
        campaign=c,
        plan=plan,
    )


class SuccessDispatcher:
    def dispatch_wave(self, requests):
        return tuple(
            DispatchResult(
                node_id=request.node_id,
                run_id=request.run_id,
                attempt=request.attempt,
                status=AttemptStatus.SUCCEEDED,
                result_sha256=("b" * 64),
            )
            for request in requests
        )


def stack():
    s = study()
    matrix = ExperimentalMatrixBuilder().build(s)
    c = campaign_for(s)
    graph = graph_for(c)
    report = AutomatedExecutionCoordinator().execute(
        campaign=c,
        graph=graph,
        dispatcher=SuccessDispatcher(),
    )
    state = state_from_execution_report(report)
    return s, matrix, c, graph, state


def metric_values(graph):
    return {
        node.node_id: (
            ObservationMetricValue(
                "accuracy",
                0.80 + node.ordinal / 100.0,
            ),
            ObservationMetricValue(
                "latency",
                1.00 + node.ordinal / 10.0,
            ),
        )
        for node in graph.nodes
    }


def test_metric_value():
    value = ObservationMetricValue(
        "accuracy",
        0.9,
    )
    assert value.value == 0.9


def test_metric_value_rejects_nan():
    with pytest.raises(ValidationError):
        ObservationMetricValue(
            "accuracy",
            float("nan"),
        )


def test_metric_sha():
    assert len(
        ObservationMetricValue(
            "accuracy",
            0.9,
        ).metric_sha256
    ) == 64


def test_validate_provenance():
    s, matrix, c, graph, state = stack()
    validate_k5_provenance(
        campaign=c,
        graph=graph,
        state=state,
        study=s,
        matrix=matrix,
    )


def test_validate_study_id_mismatch():
    s, matrix, c, graph, state = stack()
    bad = replace(
        c,
        study=StudyBinding(
            "OTHER",
            s.study_sha256,
        ),
    )
    with pytest.raises(ValidationError):
        validate_k5_provenance(
            campaign=bad,
            graph=graph,
            state=state,
            study=s,
            matrix=matrix,
        )


def test_validate_study_sha_mismatch():
    s, matrix, c, graph, state = stack()
    bad = replace(
        c,
        study=StudyBinding(
            s.study_id,
            "f" * 64,
        ),
    )
    with pytest.raises(ValidationError):
        validate_k5_provenance(
            campaign=bad,
            graph=graph,
            state=state,
            study=s,
            matrix=matrix,
        )


def test_validate_graph_state_mismatch():
    s, matrix, c, graph, state = stack()
    bad = replace(
        state,
        graph_sha256="f" * 64,
    )
    with pytest.raises(ValidationError):
        validate_k5_provenance(
            campaign=c,
            graph=graph,
            state=bad,
            study=s,
            matrix=matrix,
        )


def test_adapt():
    s, matrix, c, graph, state = stack()
    batch = CampaignObservationAdapter().adapt(
        campaign=c,
        graph=graph,
        state=state,
        study=s,
        matrix=matrix,
        metric_values_by_node=metric_values(graph),
    )
    assert len(batch.observations) == 8


def test_adapt_provenance_count():
    s, matrix, c, graph, state = stack()
    batch = CampaignObservationAdapter().adapt(
        campaign=c,
        graph=graph,
        state=state,
        study=s,
        matrix=matrix,
        metric_values_by_node=metric_values(graph),
    )
    assert len(batch.provenance) == 8


def test_batch_sha():
    s, matrix, c, graph, state = stack()
    batch = CampaignObservationAdapter().adapt(
        campaign=c,
        graph=graph,
        state=state,
        study=s,
        matrix=matrix,
        metric_values_by_node=metric_values(graph),
    )
    assert len(batch.batch_sha256) == 64


def test_observation_study_sha():
    s, matrix, c, graph, state = stack()
    batch = CampaignObservationAdapter().adapt(
        campaign=c,
        graph=graph,
        state=state,
        study=s,
        matrix=matrix,
        metric_values_by_node=metric_values(graph),
    )
    assert all(
        item.study_sha256 == s.study_sha256
        for item in batch.observations
    )


def test_observation_matrix_sha():
    s, matrix, c, graph, state = stack()
    batch = CampaignObservationAdapter().adapt(
        campaign=c,
        graph=graph,
        state=state,
        study=s,
        matrix=matrix,
        metric_values_by_node=metric_values(graph),
    )
    assert all(
        item.matrix_sha256 == matrix.matrix_sha256
        for item in batch.observations
    )


def test_provenance_source_result_sha():
    s, matrix, c, graph, state = stack()
    batch = CampaignObservationAdapter().adapt(
        campaign=c,
        graph=graph,
        state=state,
        study=s,
        matrix=matrix,
        metric_values_by_node=metric_values(graph),
    )
    assert all(
        item.source_result_sha256 == "b" * 64
        for item in batch.provenance
    )


def test_provenance_state_sha():
    s, matrix, c, graph, state = stack()
    batch = CampaignObservationAdapter().adapt(
        campaign=c,
        graph=graph,
        state=state,
        study=s,
        matrix=matrix,
        metric_values_by_node=metric_values(graph),
    )
    assert all(
        item.state_sha256 == state.state_sha256
        for item in batch.provenance
    )


def test_observation_ids_unique():
    s, matrix, c, graph, state = stack()
    batch = CampaignObservationAdapter().adapt(
        campaign=c,
        graph=graph,
        state=state,
        study=s,
        matrix=matrix,
        metric_values_by_node=metric_values(graph),
    )
    ids = [
        item.observation_id
        for item in batch.observations
    ]
    assert len(ids) == len(set(ids))


def test_adaptation_sha():
    s, matrix, c, graph, state = stack()
    batch = CampaignObservationAdapter().adapt(
        campaign=c,
        graph=graph,
        state=state,
        study=s,
        matrix=matrix,
        metric_values_by_node=metric_values(graph),
    )
    assert all(
        len(item.adaptation_sha256) == 64
        for item in batch.provenance
    )


def test_metric_input_order_invariance():
    s, matrix, c, graph, state = stack()
    values = metric_values(graph)
    reversed_values = {
        key: tuple(reversed(value))
        for key, value in values.items()
    }

    adapter = CampaignObservationAdapter()

    a = adapter.adapt(
        campaign=c,
        graph=graph,
        state=state,
        study=s,
        matrix=matrix,
        metric_values_by_node=values,
    )
    b = adapter.adapt(
        campaign=c,
        graph=graph,
        state=state,
        study=s,
        matrix=matrix,
        metric_values_by_node=reversed_values,
    )

    assert a.batch_sha256 == b.batch_sha256


def test_node_map_order_invariance():
    s, matrix, c, graph, state = stack()
    values = metric_values(graph)

    reordered = {
        key: values[key]
        for key in reversed(list(values))
    }

    adapter = CampaignObservationAdapter()

    a = adapter.adapt(
        campaign=c,
        graph=graph,
        state=state,
        study=s,
        matrix=matrix,
        metric_values_by_node=values,
    )
    b = adapter.adapt(
        campaign=c,
        graph=graph,
        state=state,
        study=s,
        matrix=matrix,
        metric_values_by_node=reordered,
    )

    assert a.batch_sha256 == b.batch_sha256


def test_unknown_node_rejected():
    s, matrix, c, graph, state = stack()
    with pytest.raises(ValidationError):
        CampaignObservationAdapter().adapt(
            campaign=c,
            graph=graph,
            state=state,
            study=s,
            matrix=matrix,
            metric_values_by_node={
                "UNKNOWN": (
                    ObservationMetricValue(
                        "accuracy",
                        0.9,
                    ),
                ),
            },
        )


def test_empty_metrics_rejected():
    s, matrix, c, graph, state = stack()
    with pytest.raises(ValidationError):
        CampaignObservationAdapter().adapt(
            campaign=c,
            graph=graph,
            state=state,
            study=s,
            matrix=matrix,
            metric_values_by_node={
                graph.nodes[0].node_id: (),
            },
        )


def test_nonmetric_value_rejected():
    s, matrix, c, graph, state = stack()
    with pytest.raises(ValidationError):
        CampaignObservationAdapter().adapt(
            campaign=c,
            graph=graph,
            state=state,
            study=s,
            matrix=matrix,
            metric_values_by_node={
                graph.nodes[0].node_id: ("bad",),
            },
        )


def test_only_successful_nodes_adapted():
    s, matrix, c, graph, state = stack()
    bad_outcome = replace(
        state.outcomes[0],
        status="failed",
        terminal_result_sha256=None,
    )
    bad_state = replace(
        state,
        outcomes=(bad_outcome,) + state.outcomes[1:],
    )

    with pytest.raises(ValidationError):
        CampaignObservationAdapter().adapt(
            campaign=c,
            graph=graph,
            state=bad_state,
            study=s,
            matrix=matrix,
            metric_values_by_node={
                graph.nodes[0].node_id: (
                    ObservationMetricValue(
                        "accuracy",
                        0.9,
                    ),
                ),
            },
        )


def test_campaign_sha_mismatch_rejected():
    s, matrix, c, graph, state = stack()
    bad_graph = replace(
        graph,
        campaign_sha256="f" * 64,
    )
    with pytest.raises(ValidationError):
        CampaignObservationAdapter().adapt(
            campaign=c,
            graph=bad_graph,
            state=state,
            study=s,
            matrix=matrix,
            metric_values_by_node={},
        )


def test_state_graph_sha_mismatch_rejected():
    s, matrix, c, graph, state = stack()
    bad_state = replace(
        state,
        graph_sha256="f" * 64,
    )
    with pytest.raises(ValidationError):
        CampaignObservationAdapter().adapt(
            campaign=c,
            graph=graph,
            state=bad_state,
            study=s,
            matrix=matrix,
            metric_values_by_node={},
        )


def test_study_binding_mismatch_rejected():
    s, matrix, c, graph, state = stack()
    bad = replace(
        c,
        study=StudyBinding(
            s.study_id,
            "f" * 64,
        ),
    )
    with pytest.raises(ValidationError):
        CampaignObservationAdapter().adapt(
            campaign=bad,
            graph=graph,
            state=state,
            study=s,
            matrix=matrix,
            metric_values_by_node={},
        )


def test_batch_to_dict():
    s, matrix, c, graph, state = stack()
    batch = CampaignObservationAdapter().adapt(
        campaign=c,
        graph=graph,
        state=state,
        study=s,
        matrix=matrix,
        metric_values_by_node=metric_values(graph),
    )
    payload = batch.to_dict()
    assert payload["schema_version"] == "k5.0"


def test_batch_deterministic_repeat():
    s, matrix, c, graph, state = stack()
    values = metric_values(graph)
    adapter = CampaignObservationAdapter()

    a = adapter.adapt(
        campaign=c,
        graph=graph,
        state=state,
        study=s,
        matrix=matrix,
        metric_values_by_node=values,
    )
    b = adapter.adapt(
        campaign=c,
        graph=graph,
        state=state,
        study=s,
        matrix=matrix,
        metric_values_by_node=values,
    )

    assert a.batch_sha256 == b.batch_sha256


def test_observation_metric_ids():
    s, matrix, c, graph, state = stack()
    batch = CampaignObservationAdapter().adapt(
        campaign=c,
        graph=graph,
        state=state,
        study=s,
        matrix=matrix,
        metric_values_by_node=metric_values(graph),
    )
    assert {
        item.metric_id
        for item in batch.observations
    } == {
        "accuracy",
        "latency",
    }


def test_target_ids_preserved():
    s, matrix, c, graph, state = stack()
    batch = CampaignObservationAdapter().adapt(
        campaign=c,
        graph=graph,
        state=state,
        study=s,
        matrix=matrix,
        metric_values_by_node=metric_values(graph),
    )
    assert {
        item.target_id
        for item in batch.observations
    } == {
        "target:a",
        "target:b",
    }


def test_provenance_observation_ids_match():
    s, matrix, c, graph, state = stack()
    batch = CampaignObservationAdapter().adapt(
        campaign=c,
        graph=graph,
        state=state,
        study=s,
        matrix=matrix,
        metric_values_by_node=metric_values(graph),
    )
    assert {
        item.observation_id
        for item in batch.provenance
    } == {
        item.observation_id
        for item in batch.observations
    }


def test_batch_state_sha_matches():
    s, matrix, c, graph, state = stack()
    batch = CampaignObservationAdapter().adapt(
        campaign=c,
        graph=graph,
        state=state,
        study=s,
        matrix=matrix,
        metric_values_by_node=metric_values(graph),
    )
    assert batch.state_sha256 == state.state_sha256


def test_batch_graph_sha_matches():
    s, matrix, c, graph, state = stack()
    batch = CampaignObservationAdapter().adapt(
        campaign=c,
        graph=graph,
        state=state,
        study=s,
        matrix=matrix,
        metric_values_by_node=metric_values(graph),
    )
    assert batch.graph_sha256 == graph.graph_sha256


def test_batch_campaign_sha_matches():
    s, matrix, c, graph, state = stack()
    batch = CampaignObservationAdapter().adapt(
        campaign=c,
        graph=graph,
        state=state,
        study=s,
        matrix=matrix,
        metric_values_by_node=metric_values(graph),
    )
    assert batch.campaign_sha256 == graph.campaign_sha256


def test_coordinate_preserved():
    s, matrix, c, graph, state = stack()
    batch = CampaignObservationAdapter().adapt(
        campaign=c,
        graph=graph,
        state=state,
        study=s,
        matrix=matrix,
        metric_values_by_node=metric_values(graph),
    )
    assert all(
        isinstance(item.coordinate, dict)
        for item in batch.provenance
    )


def test_repetition_preserved():
    s, matrix, c, graph, state = stack()
    batch = CampaignObservationAdapter().adapt(
        campaign=c,
        graph=graph,
        state=state,
        study=s,
        matrix=matrix,
        metric_values_by_node=metric_values(graph),
    )
    assert all(
        item.repetition == 1
        for item in batch.provenance
    )


def test_source_result_sha_participates_in_identity():
    s, matrix, c, graph, state = stack()
    values = metric_values(graph)

    a = CampaignObservationAdapter().adapt(
        campaign=c,
        graph=graph,
        state=state,
        study=s,
        matrix=matrix,
        metric_values_by_node=values,
    )

    modified_outcome = replace(
        state.outcomes[0],
        terminal_result_sha256="c" * 64,
    )

    modified_state = replace(
        state,
        outcomes=(modified_outcome,) + state.outcomes[1:],
    )

    b = CampaignObservationAdapter().adapt(
        campaign=c,
        graph=graph,
        state=modified_state,
        study=s,
        matrix=matrix,
        metric_values_by_node=values,
    )

    assert a.batch_sha256 != b.batch_sha256

def test_j2_cells_carry_complete_input_bundle():
    s = study()
    matrix = ExperimentalMatrixBuilder().build(s)

    expected = {
        ("dataset", "input:a", "1"),
        ("dataset", "input:b", "1"),
    }

    assert len(matrix.cells) == 2

    for cell in matrix.cells:
        assert set(cell.input_keys) == expected


def test_k5_input_is_membership_not_cell_dimension():
    s, matrix, c, graph, state = stack()

    # J2 has one cell per target here, while K2 has one run
    # per target x campaign-input. Both campaign inputs belong
    # to the J2 cell's complete study-input bundle.
    assert len(matrix.cells) == 2
    assert len(graph.nodes) == 4

    batch = CampaignObservationAdapter().adapt(
        campaign=c,
        graph=graph,
        state=state,
        study=s,
        matrix=matrix,
        metric_values_by_node=metric_values(graph),
    )

    assert len(batch.observations) == 8

    cells_by_target = {
        cell.target.target_id: cell.cell_id
        for cell in matrix.cells
    }

    for item in batch.provenance:
        assert item.cell_id == cells_by_target[item.target_id]
