from dataclasses import replace

import pytest

from kernel.exceptions import ValidationError
from scientific_campaign import (
    CampaignAnalysisPolicy,
    CampaignExecutionPolicy,
    CampaignInputBinding,
    CampaignMaterializer,
    CampaignMode,
    CampaignRunGraph,
    CampaignTargetBinding,
    ExecutionBudget,
    FailurePolicy,
    ScientificCampaignDefinition,
    ScientificCampaignPlanner,
    StudyBinding,
    RuntimeBinding,
    CampaignRunNode,
    CampaignDependency,
    ExecutionWave,
    RunNodeKind,
    audit_materialization,
)


def campaign(*, deterministic_order=True, concurrency=2):
    return ScientificCampaignDefinition(
        campaign_id="CAMPAIGN-K2",
        title="K2 materialization",
        study=StudyBinding(
            "STUDY-K2",
            "a" * 64,
        ),
        inputs=(
            CampaignInputBinding(
                "input:a",
                "1",
                "dataset",
                "b" * 64,
            ),
            CampaignInputBinding(
                "input:b",
                "1",
                "prompt",
                "c" * 64,
            ),
        ),
        targets=(
            CampaignTargetBinding(
                "target:a",
                "provider-a",
                "model-a",
                "d" * 64,
            ),
            CampaignTargetBinding(
                "target:b",
                "provider-b",
                "model-b",
                "e" * 64,
            ),
        ),
        budget=ExecutionBudget(
            max_runs=10,
            max_failures=2,
            max_retries_per_run=1,
        ),
        execution_policy=CampaignExecutionPolicy(
            mode=CampaignMode.BATCH,
            failure_policy=FailurePolicy.RETRY,
            concurrency=concurrency,
            deterministic_order=deterministic_order,
        ),
        analysis_policy=CampaignAnalysisPolicy(),
    )


def stack(**kwargs):
    c = campaign(**kwargs)
    plan = ScientificCampaignPlanner().build_plan(c)
    graph = CampaignMaterializer().materialize(
        campaign=c,
        plan=plan,
    )
    return c, plan, graph


def test_runtime_binding():
    binding = RuntimeBinding(
        "R1",
        "H",
        "handler",
        "provider",
        "model",
    )
    assert binding.bridge_phase == "H"


def test_runtime_binding_rejects_non_h_bridge():
    with pytest.raises(ValidationError):
        RuntimeBinding(
            "R1",
            "J",
            "handler",
        )


def test_runtime_binding_sha():
    binding = RuntimeBinding(
        "R1",
        "H",
        "handler",
    )
    assert len(binding.binding_sha256) == 64


def test_materialize_graph():
    _, _, graph = stack()
    assert isinstance(graph, CampaignRunGraph)


def test_materialize_node_count():
    _, _, graph = stack()
    assert len(graph.nodes) == 4


def test_materialize_run_inventory():
    _, plan, graph = stack()
    assert {
        x.run_id for x in graph.nodes
    } == {
        x.run_id for x in plan.cells
    }


def test_materialize_runtime_provider():
    _, _, graph = stack()
    providers = {
        x.runtime_binding.provider_id
        for x in graph.nodes
    }
    assert providers == {
        "provider-a",
        "provider-b",
    }


def test_materialize_runtime_model():
    _, _, graph = stack()
    models = {
        x.runtime_binding.model_id
        for x in graph.nodes
    }
    assert models == {
        "model-a",
        "model-b",
    }


def test_node_ids_unique():
    _, _, graph = stack()
    ids = [x.node_id for x in graph.nodes]
    assert len(ids) == len(set(ids))


def test_node_sha():
    _, _, graph = stack()
    assert all(
        len(x.node_sha256) == 64
        for x in graph.nodes
    )


def test_graph_sha_stable():
    a = stack()[2]
    b = stack()[2]
    assert a.graph_sha256 == b.graph_sha256


def test_graph_sha_length():
    assert len(stack()[2].graph_sha256) == 64


def test_graph_records_plan_sha():
    _, plan, graph = stack()
    assert graph.plan_sha256 == plan.plan_sha256


def test_graph_records_campaign_sha():
    _, plan, graph = stack()
    assert graph.campaign_sha256 == plan.campaign_sha256


def test_deterministic_order_builds_chain_dependencies():
    _, _, graph = stack(
        deterministic_order=True,
    )
    assert len(graph.dependencies) == 3


def test_deterministic_order_builds_single_node_waves():
    _, _, graph = stack(
        deterministic_order=True,
    )
    assert len(graph.execution_waves) == 4
    assert all(
        len(wave.node_ids) == 1
        for wave in graph.execution_waves
    )


def test_parallel_order_has_no_dependencies():
    _, _, graph = stack(
        deterministic_order=False,
        concurrency=2,
    )
    assert graph.dependencies == ()


def test_parallel_order_respects_concurrency():
    _, _, graph = stack(
        deterministic_order=False,
        concurrency=2,
    )
    assert len(graph.execution_waves) == 2
    assert all(
        len(wave.node_ids) == 2
        for wave in graph.execution_waves
    )


def test_parallel_last_wave_can_be_partial():
    c = replace(
        campaign(
            deterministic_order=False,
            concurrency=3,
        ),
        targets=(
            CampaignTargetBinding(
                "target:a",
                "provider-a",
                "model-a",
            ),
        ),
    )
    plan = ScientificCampaignPlanner().build_plan(c)
    graph = CampaignMaterializer().materialize(
        campaign=c,
        plan=plan,
    )
    assert len(graph.execution_waves) == 1
    assert len(graph.execution_waves[0].node_ids) == 2


def test_execution_wave_sha():
    _, _, graph = stack()
    assert all(
        len(wave.wave_sha256) == 64
        for wave in graph.execution_waves
    )


def test_dependency_sha():
    _, _, graph = stack()
    assert all(
        len(dep.dependency_sha256) == 64
        for dep in graph.dependencies
    )


def test_dependency_self_reference_rejected():
    with pytest.raises(ValidationError):
        CampaignDependency(
            "NODE",
            "NODE",
        )


def test_graph_unknown_upstream_rejected():
    _, _, graph = stack()

    with pytest.raises(ValidationError):
        CampaignRunGraph(
            campaign_id=graph.campaign_id,
            campaign_sha256=graph.campaign_sha256,
            plan_sha256=graph.plan_sha256,
            nodes=graph.nodes,
            dependencies=(
                CampaignDependency(
                    "UNKNOWN",
                    graph.nodes[0].node_id,
                ),
            ),
            execution_waves=graph.execution_waves,
        )


def test_graph_unknown_downstream_rejected():
    _, _, graph = stack()
    with pytest.raises(ValidationError):
        CampaignRunGraph(
            campaign_id=graph.campaign_id,
            campaign_sha256=graph.campaign_sha256,
            plan_sha256=graph.plan_sha256,
            nodes=graph.nodes,
            dependencies=(
                CampaignDependency(
                    graph.nodes[0].node_id,
                    "UNKNOWN",
                ),
            ),
            execution_waves=graph.execution_waves,
        )


def test_graph_duplicate_node_ids_rejected():
    _, _, graph = stack()
    duplicate = replace(
        graph.nodes[1],
        node_id=graph.nodes[0].node_id,
    )
    with pytest.raises(ValidationError):
        CampaignRunGraph(
            campaign_id=graph.campaign_id,
            campaign_sha256=graph.campaign_sha256,
            plan_sha256=graph.plan_sha256,
            nodes=(graph.nodes[0], duplicate) + graph.nodes[2:],
            dependencies=(),
            execution_waves=(
                ExecutionWave(
                    1,
                    tuple(
                        x.node_id
                        for x in (graph.nodes[0], duplicate) + graph.nodes[2:]
                    ),
                ),
            ),
        )


def test_graph_duplicate_run_ids_rejected():
    _, _, graph = stack()
    duplicate = replace(
        graph.nodes[1],
        run_id=graph.nodes[0].run_id,
    )
    with pytest.raises(ValidationError):
        CampaignRunGraph(
            campaign_id=graph.campaign_id,
            campaign_sha256=graph.campaign_sha256,
            plan_sha256=graph.plan_sha256,
            nodes=(graph.nodes[0], duplicate) + graph.nodes[2:],
            dependencies=(),
            execution_waves=(
                ExecutionWave(
                    1,
                    tuple(
                        x.node_id
                        for x in (graph.nodes[0], duplicate) + graph.nodes[2:]
                    ),
                ),
            ),
        )


def test_graph_wave_missing_node_rejected():
    _, _, graph = stack()
    with pytest.raises(ValidationError):
        CampaignRunGraph(
            campaign_id=graph.campaign_id,
            campaign_sha256=graph.campaign_sha256,
            plan_sha256=graph.plan_sha256,
            nodes=graph.nodes,
            dependencies=(),
            execution_waves=(
                ExecutionWave(
                    1,
                    tuple(
                        x.node_id
                        for x in graph.nodes[:-1]
                    ),
                ),
            ),
        )


def test_graph_wave_duplicate_node_rejected():
    _, _, graph = stack()
    with pytest.raises(ValidationError):
        CampaignRunGraph(
            campaign_id=graph.campaign_id,
            campaign_sha256=graph.campaign_sha256,
            plan_sha256=graph.plan_sha256,
            nodes=graph.nodes,
            dependencies=(),
            execution_waves=(
                ExecutionWave(
                    1,
                    tuple(
                        x.node_id
                        for x in graph.nodes
                    ),
                ),
                ExecutionWave(
                    2,
                    (graph.nodes[0].node_id,),
                ),
            ),
        )


def test_graph_cycle_rejected():
    _, _, graph = stack(
        deterministic_order=False,
    )
    a = graph.nodes[0].node_id
    b = graph.nodes[1].node_id

    with pytest.raises(ValidationError):
        CampaignRunGraph(
            campaign_id=graph.campaign_id,
            campaign_sha256=graph.campaign_sha256,
            plan_sha256=graph.plan_sha256,
            nodes=graph.nodes,
            dependencies=(
                CampaignDependency(a, b),
                CampaignDependency(b, a),
            ),
            execution_waves=graph.execution_waves,
        )


def test_materializer_plan_campaign_id_mismatch():
    c, plan, _ = stack()
    bad = replace(
        plan,
        campaign_id="OTHER",
    )
    with pytest.raises(ValidationError):
        CampaignMaterializer().materialize(
            campaign=c,
            plan=bad,
        )


def test_materializer_plan_campaign_sha_mismatch():
    c, plan, _ = stack()
    bad = replace(
        plan,
        campaign_sha256="f" * 64,
    )
    with pytest.raises(ValidationError):
        CampaignMaterializer().materialize(
            campaign=c,
            plan=bad,
        )


def test_materializer_target_missing_rejected():
    c, plan, _ = stack()
    bad_cell = replace(
        plan.cells[0],
        target_id="missing",
    )
    bad_plan = replace(
        plan,
        cells=(bad_cell,) + plan.cells[1:],
    )
    with pytest.raises(ValidationError):
        CampaignMaterializer().materialize(
            campaign=c,
            plan=bad_plan,
        )


def test_materialization_audit():
    c, plan, graph = stack()
    audit = audit_materialization(
        campaign=c,
        plan=plan,
        graph=graph,
    )
    assert audit.node_count == 4


def test_materialization_audit_sha():
    c, plan, graph = stack()
    audit = audit_materialization(
        campaign=c,
        plan=plan,
        graph=graph,
    )
    assert len(audit.audit_sha256) == 64


def test_materialization_audit_graph_plan_mismatch():
    c, plan, graph = stack()
    bad = replace(
        graph,
        plan_sha256="f" * 64,
    )
    with pytest.raises(ValidationError):
        audit_materialization(
            campaign=c,
            plan=plan,
            graph=bad,
        )


def test_materialization_audit_run_inventory_mismatch():
    c, plan, graph = stack()
    replacement = replace(
        graph.nodes[0],
        run_id="RUN-OTHER",
    )
    bad = CampaignRunGraph(
        campaign_id=graph.campaign_id,
        campaign_sha256=graph.campaign_sha256,
        plan_sha256=graph.plan_sha256,
        nodes=(replacement,) + graph.nodes[1:],
        dependencies=(),
        execution_waves=(
            ExecutionWave(
                1,
                tuple(
                    x.node_id
                    for x in (replacement,) + graph.nodes[1:]
                ),
            ),
        ),
    )
    with pytest.raises(ValidationError):
        audit_materialization(
            campaign=c,
            plan=plan,
            graph=bad,
        )


def test_materialization_permutation_invariant_inputs():
    c = campaign()
    reordered = replace(
        c,
        inputs=tuple(reversed(c.inputs)),
    )
    planner = ScientificCampaignPlanner()
    materializer = CampaignMaterializer()

    graph_a = materializer.materialize(
        campaign=c,
        plan=planner.build_plan(c),
    )
    graph_b = materializer.materialize(
        campaign=reordered,
        plan=planner.build_plan(reordered),
    )

    assert graph_a.graph_sha256 == graph_b.graph_sha256


def test_materialization_permutation_invariant_targets():
    c = campaign()
    reordered = replace(
        c,
        targets=tuple(reversed(c.targets)),
    )
    planner = ScientificCampaignPlanner()
    materializer = CampaignMaterializer()

    graph_a = materializer.materialize(
        campaign=c,
        plan=planner.build_plan(c),
    )
    graph_b = materializer.materialize(
        campaign=reordered,
        plan=planner.build_plan(reordered),
    )

    assert graph_a.graph_sha256 == graph_b.graph_sha256


def test_materialization_graph_to_dict():
    _, _, graph = stack()
    payload = graph.to_dict()
    assert payload["schema_version"] == "k2.0"
    assert len(payload["graph_sha256"]) == 64


def test_node_kind_is_execution():
    _, _, graph = stack()
    assert all(
        node.kind == RunNodeKind.EXECUTION
        for node in graph.nodes
    )


def test_runtime_handler():
    _, _, graph = stack()
    assert all(
        node.runtime_binding.handler
        == "campaign_execution_runtime"
        for node in graph.nodes
    )


def test_graph_nodes_ordered_by_ordinal():
    _, _, graph = stack()
    assert [
        node.ordinal
        for node in graph.nodes
    ] == [1, 2, 3, 4]


def test_wave_indices_canonical():
    _, _, graph = stack()
    assert [
        wave.wave_index
        for wave in graph.execution_waves
    ] == [1, 2, 3, 4]


def test_parallel_wave_indices_canonical():
    _, _, graph = stack(
        deterministic_order=False,
        concurrency=2,
    )
    assert [
        wave.wave_index
        for wave in graph.execution_waves
    ] == [1, 2]
