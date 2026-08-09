from dataclasses import replace

import pytest

from kernel.exceptions import ValidationError
from scientific_campaign import (
    AttemptStatus,
    AutomatedExecutionCoordinator,
    CampaignExecutionPolicy,
    CampaignInputBinding,
    CampaignMaterializer,
    CampaignResumePlanner,
    CampaignStateSnapshot,
    CampaignStateStatus,
    CampaignTargetBinding,
    DispatchResult,
    DurableCampaignStateBridge,
    ExecutionBudget,
    ExecutionStatus,
    FailurePolicy,
    InMemoryCampaignStateBackend,
    ScientificCampaignDefinition,
    ScientificCampaignPlanner,
    StudyBinding,
    merge_resumed_outcomes,
    partial_state,
    state_from_execution_report,
    state_from_json_bytes,
    state_json_bytes,
)


def campaign():
    return ScientificCampaignDefinition(
        campaign_id="CAMPAIGN-K4",
        title="K4 durable state",
        study=StudyBinding(
            "STUDY-K4",
            "a" * 64,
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
            max_failures=4,
            max_retries_per_run=0,
        ),
        execution_policy=CampaignExecutionPolicy(
            failure_policy=FailurePolicy.CONTINUE,
            concurrency=2,
            deterministic_order=False,
        ),
    )


def graph_for(c):
    plan = ScientificCampaignPlanner().build_plan(c)
    return CampaignMaterializer().materialize(
        campaign=c,
        plan=plan,
    )


def success_result(request):
    return DispatchResult(
        node_id=request.node_id,
        run_id=request.run_id,
        attempt=request.attempt,
        status=AttemptStatus.SUCCEEDED,
        result_sha256="b" * 64,
    )


class SuccessDispatcher:
    def dispatch_wave(self, requests):
        return tuple(
            success_result(request)
            for request in requests
        )


class SelectiveDispatcher:
    def __init__(self, fail_node_ids):
        self.fail_node_ids = set(fail_node_ids)

    def dispatch_wave(self, requests):
        results = []
        for request in requests:
            if request.node_id in self.fail_node_ids:
                results.append(
                    DispatchResult(
                        node_id=request.node_id,
                        run_id=request.run_id,
                        attempt=request.attempt,
                        status=AttemptStatus.FAILED,
                        error_type="Interrupted",
                        error_message="interrupted",
                    )
                )
            else:
                results.append(success_result(request))
        return tuple(results)


def full_report():
    c = campaign()
    graph = graph_for(c)
    report = AutomatedExecutionCoordinator().execute(
        campaign=c,
        graph=graph,
        dispatcher=SuccessDispatcher(),
    )
    return c, graph, report


def interrupted_state():
    c = campaign()
    graph = graph_for(c)
    fail = {
        graph.nodes[2].node_id,
        graph.nodes[3].node_id,
    }
    report = AutomatedExecutionCoordinator().execute(
        campaign=c,
        graph=graph,
        dispatcher=SelectiveDispatcher(fail),
    )
    state = state_from_execution_report(
        report,
        status=CampaignStateStatus.INTERRUPTED,
    )
    return c, graph, report, state


def test_state_from_complete_report():
    _, _, report = full_report()
    state = state_from_execution_report(report)
    assert state.status == CampaignStateStatus.COMPLETE


def test_state_from_incomplete_report():
    _, _, _, state = interrupted_state()
    assert state.status == CampaignStateStatus.INTERRUPTED


def test_state_sha():
    _, _, report = full_report()
    state = state_from_execution_report(report)
    assert len(state.state_sha256) == 64


def test_state_outcome_order_canonical():
    _, _, report = full_report()
    state = CampaignStateSnapshot(
        report.campaign_id,
        report.campaign_sha256,
        report.graph_sha256,
        CampaignStateStatus.COMPLETE,
        tuple(reversed(report.outcomes)),
    )
    assert [x.ordinal for x in state.outcomes] == [1, 2, 3, 4]


def test_state_sha_permutation_invariant():
    _, _, report = full_report()
    a = CampaignStateSnapshot(
        report.campaign_id,
        report.campaign_sha256,
        report.graph_sha256,
        CampaignStateStatus.COMPLETE,
        report.outcomes,
    )
    b = CampaignStateSnapshot(
        report.campaign_id,
        report.campaign_sha256,
        report.graph_sha256,
        CampaignStateStatus.COMPLETE,
        tuple(reversed(report.outcomes)),
    )
    assert a.state_sha256 == b.state_sha256


def test_duplicate_state_node_rejected():
    _, _, report = full_report()
    with pytest.raises(ValidationError):
        CampaignStateSnapshot(
            report.campaign_id,
            report.campaign_sha256,
            report.graph_sha256,
            CampaignStateStatus.COMPLETE,
            (report.outcomes[0], report.outcomes[0]),
        )


def test_state_successful_node_ids():
    _, _, report = full_report()
    state = state_from_execution_report(report)
    assert len(state.successful_node_ids) == 4


def test_state_json_deterministic():
    _, _, report = full_report()
    state = state_from_execution_report(report)
    assert state_json_bytes(state) == state_json_bytes(state)


def test_state_json_roundtrip():
    _, _, report = full_report()
    state = state_from_execution_report(report)
    restored = state_from_json_bytes(
        state_json_bytes(state)
    )
    assert restored.state_sha256 == state.state_sha256


def test_state_json_invalid_rejected():
    with pytest.raises(ValidationError):
        state_from_json_bytes(b"not json")


def test_state_json_tamper_rejected():
    _, _, report = full_report()
    state = state_from_execution_report(report)
    data = state_json_bytes(state).replace(
        b'"complete"',
        b'"interrupted"',
        1,
    )
    with pytest.raises(ValidationError):
        state_from_json_bytes(data)


def test_backend_roundtrip():
    backend = InMemoryCampaignStateBackend()
    backend.write_bytes("x", b"abc")
    assert backend.read_bytes("x") == b"abc"


def test_backend_missing_rejected():
    backend = InMemoryCampaignStateBackend()
    with pytest.raises(ValidationError):
        backend.read_bytes("missing")


def test_bridge_save():
    _, _, report = full_report()
    state = state_from_execution_report(report)
    backend = InMemoryCampaignStateBackend()
    checkpoint = DurableCampaignStateBridge().save(
        state=state,
        backend=backend,
    )
    assert checkpoint.state_sha256 == state.state_sha256


def test_bridge_locator_is_content_addressed():
    _, _, report = full_report()
    state = state_from_execution_report(report)
    backend = InMemoryCampaignStateBackend()
    checkpoint = DurableCampaignStateBridge().save(
        state=state,
        backend=backend,
    )
    assert state.state_sha256 in checkpoint.locator


def test_bridge_load():
    _, _, report = full_report()
    state = state_from_execution_report(report)
    backend = InMemoryCampaignStateBackend()
    bridge = DurableCampaignStateBridge()
    checkpoint = bridge.save(
        state=state,
        backend=backend,
    )
    restored = bridge.load(
        checkpoint=checkpoint,
        backend=backend,
    )
    assert restored.state_sha256 == state.state_sha256


def test_bridge_checkpoint_sha():
    _, _, report = full_report()
    state = state_from_execution_report(report)
    backend = InMemoryCampaignStateBackend()
    checkpoint = DurableCampaignStateBridge().save(
        state=state,
        backend=backend,
    )
    assert len(checkpoint.checkpoint_sha256) == 64


def test_bridge_tampered_bytes_rejected():
    _, _, report = full_report()
    state = state_from_execution_report(report)
    backend = InMemoryCampaignStateBackend()
    bridge = DurableCampaignStateBridge()
    checkpoint = bridge.save(
        state=state,
        backend=backend,
    )
    backend.write_bytes(
        checkpoint.locator,
        backend.read_bytes(checkpoint.locator).replace(
            b'"complete"',
            b'"interrupted"',
            1,
        ),
    )
    with pytest.raises(ValidationError):
        bridge.load(
            checkpoint=checkpoint,
            backend=backend,
        )


def test_resume_plan():
    c, graph, _, state = interrupted_state()
    plan = CampaignResumePlanner().build_resume_plan(
        campaign=c,
        graph=graph,
        state=state,
    )
    assert len(plan.protected_success_node_ids) == 2
    assert len(plan.resume_node_ids) == 2


def test_resume_never_contains_success():
    c, graph, _, state = interrupted_state()
    plan = CampaignResumePlanner().build_resume_plan(
        campaign=c,
        graph=graph,
        state=state,
    )
    assert not (
        set(plan.protected_success_node_ids)
        & set(plan.resume_node_ids)
    )


def test_resume_sha():
    c, graph, _, state = interrupted_state()
    plan = CampaignResumePlanner().build_resume_plan(
        campaign=c,
        graph=graph,
        state=state,
    )
    assert len(plan.resume_sha256) == 64


def test_resume_deterministic():
    c, graph, _, state = interrupted_state()
    planner = CampaignResumePlanner()
    a = planner.build_resume_plan(
        campaign=c,
        graph=graph,
        state=state,
    )
    b = planner.build_resume_plan(
        campaign=c,
        graph=graph,
        state=state,
    )
    assert a.resume_sha256 == b.resume_sha256


def test_resume_campaign_id_mismatch():
    c, graph, _, state = interrupted_state()
    bad = replace(
        state,
        campaign_id="OTHER",
    )
    with pytest.raises(ValidationError):
        CampaignResumePlanner().build_resume_plan(
            campaign=c,
            graph=graph,
            state=bad,
        )


def test_resume_campaign_sha_mismatch():
    c, graph, _, state = interrupted_state()
    bad = replace(
        state,
        campaign_sha256="f" * 64,
    )
    with pytest.raises(ValidationError):
        CampaignResumePlanner().build_resume_plan(
            campaign=c,
            graph=graph,
            state=bad,
        )


def test_resume_graph_sha_mismatch():
    c, graph, _, state = interrupted_state()
    bad = replace(
        state,
        graph_sha256="f" * 64,
    )
    with pytest.raises(ValidationError):
        CampaignResumePlanner().build_resume_plan(
            campaign=c,
            graph=graph,
            state=bad,
        )


def test_partial_state():
    c, graph, report = full_report()
    state = partial_state(
        campaign_id=c.campaign_id,
        campaign_sha256=graph.campaign_sha256,
        graph=graph,
        outcomes=report.outcomes[:2],
    )
    assert len(state.outcomes) == 2


def test_partial_state_unknown_node_rejected():
    c, graph, report = full_report()
    bad = replace(
        report.outcomes[0],
        node_id="UNKNOWN",
    )
    with pytest.raises(ValidationError):
        partial_state(
            campaign_id=c.campaign_id,
            campaign_sha256=graph.campaign_sha256,
            graph=graph,
            outcomes=(bad,),
        )


def test_resume_from_partial_state():
    c, graph, report = full_report()
    state = partial_state(
        campaign_id=c.campaign_id,
        campaign_sha256=graph.campaign_sha256,
        graph=graph,
        outcomes=report.outcomes[:2],
    )
    plan = CampaignResumePlanner().build_resume_plan(
        campaign=c,
        graph=graph,
        state=state,
    )
    assert len(plan.protected_success_node_ids) == 2
    assert len(plan.resume_node_ids) == 2


def test_merge_preserves_successful_outcomes():
    c, graph, report = full_report()
    interrupted = partial_state(
        campaign_id=c.campaign_id,
        campaign_sha256=graph.campaign_sha256,
        graph=graph,
        outcomes=report.outcomes[:2],
    )
    merged = merge_resumed_outcomes(
        original_state=interrupted,
        resumed_outcomes=report.outcomes[2:],
    )
    assert len(merged.outcomes) == 4


def test_merge_rejects_replacing_success():
    c, graph, report = full_report()
    interrupted = partial_state(
        campaign_id=c.campaign_id,
        campaign_sha256=graph.campaign_sha256,
        graph=graph,
        outcomes=report.outcomes[:2],
    )
    with pytest.raises(ValidationError):
        merge_resumed_outcomes(
            original_state=interrupted,
            resumed_outcomes=report.outcomes,
        )


def test_resume_equivalence_to_continuous_state():
    c, graph, full = full_report()

    interrupted = partial_state(
        campaign_id=c.campaign_id,
        campaign_sha256=graph.campaign_sha256,
        graph=graph,
        outcomes=full.outcomes[:2],
    )

    merged = merge_resumed_outcomes(
        original_state=interrupted,
        resumed_outcomes=full.outcomes[2:],
    )

    continuous = state_from_execution_report(full)

    assert merged.state_sha256 == continuous.state_sha256


def test_checkpoint_deterministic():
    _, _, report = full_report()
    state = state_from_execution_report(report)
    a_backend = InMemoryCampaignStateBackend()
    b_backend = InMemoryCampaignStateBackend()
    bridge = DurableCampaignStateBridge()
    a = bridge.save(state=state, backend=a_backend)
    b = bridge.save(state=state, backend=b_backend)
    assert a.checkpoint_sha256 == b.checkpoint_sha256


def test_state_status_string():
    _, _, report = full_report()
    state = CampaignStateSnapshot(
        report.campaign_id,
        report.campaign_sha256,
        report.graph_sha256,
        "complete",
        report.outcomes,
    )
    assert state.status == CampaignStateStatus.COMPLETE


def test_complete_state_all_success():
    _, _, report = full_report()
    state = state_from_execution_report(report)
    assert len(state.successful_node_ids) == len(state.outcomes)


def test_interrupted_state_success_subset():
    _, _, _, state = interrupted_state()
    assert 0 < len(state.successful_node_ids) < len(state.outcomes)


def test_resume_plan_satisfied_equals_protected():
    c, graph, _, state = interrupted_state()
    plan = CampaignResumePlanner().build_resume_plan(
        campaign=c,
        graph=graph,
        state=state,
    )
    assert plan.satisfied_node_ids == plan.protected_success_node_ids


def test_checkpoint_load_wrong_state_sha():
    _, _, report = full_report()
    state = state_from_execution_report(report)
    backend = InMemoryCampaignStateBackend()
    bridge = DurableCampaignStateBridge()
    checkpoint = bridge.save(state=state, backend=backend)
    bad = replace(checkpoint, state_sha256="f" * 64)
    with pytest.raises(ValidationError):
        bridge.load(checkpoint=bad, backend=backend)


def test_checkpoint_load_wrong_graph_sha():
    _, _, report = full_report()
    state = state_from_execution_report(report)
    backend = InMemoryCampaignStateBackend()
    bridge = DurableCampaignStateBridge()
    checkpoint = bridge.save(state=state, backend=backend)
    bad = replace(checkpoint, graph_sha256="f" * 64)
    with pytest.raises(ValidationError):
        bridge.load(checkpoint=bad, backend=backend)


def test_checkpoint_load_wrong_campaign_sha():
    _, _, report = full_report()
    state = state_from_execution_report(report)
    backend = InMemoryCampaignStateBackend()
    bridge = DurableCampaignStateBridge()
    checkpoint = bridge.save(state=state, backend=backend)
    bad = replace(checkpoint, campaign_sha256="f" * 64)
    with pytest.raises(ValidationError):
        bridge.load(checkpoint=bad, backend=backend)


def test_state_to_dict_sha():
    _, _, report = full_report()
    state = state_from_execution_report(report)
    payload = state.to_dict()
    assert payload["schema_version"] == "k4.0"
    assert payload["state_sha256"] == state.state_sha256


def test_resume_plan_to_dict_sha():
    c, graph, _, state = interrupted_state()
    plan = CampaignResumePlanner().build_resume_plan(
        campaign=c,
        graph=graph,
        state=state,
    )
    assert len(plan.to_dict()["resume_node_ids"]) == 2


def test_backend_rejects_nonbytes():
    backend = InMemoryCampaignStateBackend()
    with pytest.raises(ValidationError):
        backend.write_bytes("x", "not-bytes")


def test_state_roundtrip_preserves_outcomes():
    _, _, report = full_report()
    state = state_from_execution_report(report)
    restored = state_from_json_bytes(state_json_bytes(state))
    assert [
        item.to_dict()
        for item in restored.outcomes
    ] == [
        item.to_dict()
        for item in state.outcomes
    ]


def test_resume_full_complete_has_empty_resume():
    c, graph, report = full_report()
    state = state_from_execution_report(report)
    plan = CampaignResumePlanner().build_resume_plan(
        campaign=c,
        graph=graph,
        state=state,
    )
    assert plan.resume_node_ids == ()
    assert len(plan.protected_success_node_ids) == 4
