from dataclasses import replace

import pytest

from kernel.exceptions import ValidationError
from scientific_campaign import (
    AttemptStatus,
    AutomatedExecutionCoordinator,
    CallableWaveDispatcher,
    CampaignExecutionPolicy,
    CampaignInputBinding,
    CampaignMaterializer,
    CampaignTargetBinding,
    DispatchResult,
    ExecutionBudget,
    ExecutionRequest,
    ExecutionStatus,
    FailurePolicy,
    ScientificCampaignDefinition,
    ScientificCampaignPlanner,
    StudyBinding,
)


def campaign(
    *,
    deterministic_order=False,
    concurrency=2,
    failure_policy=FailurePolicy.RETRY,
    retries=1,
    max_failures=2,
):
    return ScientificCampaignDefinition(
        campaign_id="CAMPAIGN-K3",
        title="K3 execution coordinator",
        study=StudyBinding(
            "STUDY-K3",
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
            max_failures=max_failures,
            max_retries_per_run=retries,
        ),
        execution_policy=CampaignExecutionPolicy(
            failure_policy=failure_policy,
            concurrency=concurrency,
            deterministic_order=deterministic_order,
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
        result_sha256=("b" * 64),
        duration_seconds=0.1,
    )


class SuccessDispatcher:
    def __init__(self, *, reverse=False):
        self.reverse = reverse
        self.calls = []

    def dispatch_wave(self, requests):
        self.calls.append(requests)
        results = [
            success_result(request)
            for request in requests
        ]
        if self.reverse:
            results.reverse()
        return tuple(results)


class FirstAttemptFailureDispatcher:
    def __init__(self):
        self.calls = []

    def dispatch_wave(self, requests):
        self.calls.append(requests)
        results = []
        for request in requests:
            if request.attempt == 1:
                results.append(
                    DispatchResult(
                        node_id=request.node_id,
                        run_id=request.run_id,
                        attempt=request.attempt,
                        status=AttemptStatus.FAILED,
                        error_type="TransientError",
                        error_message="retry me",
                    )
                )
            else:
                results.append(success_result(request))
        return tuple(reversed(results))


class SelectiveFailureDispatcher:
    def __init__(self, failing_ordinal_ids):
        self.failing_node_ids = set(failing_ordinal_ids)

    def dispatch_wave(self, requests):
        results = []
        for request in requests:
            if request.node_id in self.failing_node_ids:
                results.append(
                    DispatchResult(
                        node_id=request.node_id,
                        run_id=request.run_id,
                        attempt=request.attempt,
                        status=AttemptStatus.FAILED,
                        error_type="FatalError",
                        error_message="fatal",
                    )
                )
            else:
                results.append(success_result(request))
        return tuple(results)


def test_execution_request_sha():
    request = ExecutionRequest(
        "N", "R", "a" * 64, "I", "T",
        "P", "M", "RT", "handler", 1,
    )
    assert len(request.request_sha256) == 64


def test_execution_request_attempt_zero_rejected():
    with pytest.raises(ValidationError):
        ExecutionRequest(
            "N", "R", "a" * 64, "I", "T",
            "P", "M", "RT", "handler", 0,
        )


def test_success_dispatch_requires_result_sha():
    with pytest.raises(ValidationError):
        DispatchResult(
            "N", "R", 1, AttemptStatus.SUCCEEDED,
        )


def test_failed_dispatch_requires_error_type():
    with pytest.raises(ValidationError):
        DispatchResult(
            "N", "R", 1, AttemptStatus.FAILED,
        )


def test_dispatch_sha():
    result = DispatchResult(
        "N", "R", 1,
        AttemptStatus.SUCCEEDED,
        result_sha256="b" * 64,
    )
    assert len(result.dispatch_sha256) == 64


def test_callable_dispatcher():
    dispatcher = CallableWaveDispatcher(
        lambda requests: tuple(
            success_result(request)
            for request in requests
        )
    )
    request = ExecutionRequest(
        "N", "R", "a" * 64, "I", "T",
        "P", "M", "RT", "handler", 1,
    )
    assert len(tuple(dispatcher.dispatch_wave((request,)))) == 1


def test_all_success():
    c = campaign()
    graph = graph_for(c)
    report = AutomatedExecutionCoordinator().execute(
        campaign=c,
        graph=graph,
        dispatcher=SuccessDispatcher(),
    )
    assert report.succeeded_count == 4


def test_all_success_complete():
    c = campaign()
    report = AutomatedExecutionCoordinator().execute(
        campaign=c,
        graph=graph_for(c),
        dispatcher=SuccessDispatcher(),
    )
    assert report.complete


def test_report_sha():
    c = campaign()
    report = AutomatedExecutionCoordinator().execute(
        campaign=c,
        graph=graph_for(c),
        dispatcher=SuccessDispatcher(),
    )
    assert len(report.report_sha256) == 64


def test_report_order_canonical():
    c = campaign()
    report = AutomatedExecutionCoordinator().execute(
        campaign=c,
        graph=graph_for(c),
        dispatcher=SuccessDispatcher(reverse=True),
    )
    assert [x.ordinal for x in report.outcomes] == [1, 2, 3, 4]


def test_completion_order_invariance():
    c = campaign()
    graph = graph_for(c)
    a = AutomatedExecutionCoordinator().execute(
        campaign=c,
        graph=graph,
        dispatcher=SuccessDispatcher(reverse=False),
    )
    b = AutomatedExecutionCoordinator().execute(
        campaign=c,
        graph=graph,
        dispatcher=SuccessDispatcher(reverse=True),
    )
    assert a.report_sha256 == b.report_sha256


def test_parallel_wave_count_dispatch():
    c = campaign(concurrency=2)
    graph = graph_for(c)
    dispatcher = SuccessDispatcher()
    AutomatedExecutionCoordinator().execute(
        campaign=c,
        graph=graph,
        dispatcher=dispatcher,
    )
    assert len(dispatcher.calls) == 2


def test_serial_graph_dispatch_count():
    c = campaign(
        deterministic_order=True,
        concurrency=4,
    )
    graph = graph_for(c)
    dispatcher = SuccessDispatcher()
    AutomatedExecutionCoordinator().execute(
        campaign=c,
        graph=graph,
        dispatcher=dispatcher,
    )
    assert len(dispatcher.calls) == 4


def test_retry_policy_retries():
    c = campaign(
        failure_policy=FailurePolicy.RETRY,
        retries=1,
    )
    graph = graph_for(c)
    dispatcher = FirstAttemptFailureDispatcher()

    report = AutomatedExecutionCoordinator().execute(
        campaign=c,
        graph=graph,
        dispatcher=dispatcher,
    )

    assert report.succeeded_count == 4
    assert all(
        len(outcome.attempts) == 2
        for outcome in report.outcomes
    )


def test_continue_policy_does_not_retry():
    c = campaign(
        failure_policy=FailurePolicy.CONTINUE,
        retries=5,
        max_failures=10,
    )
    graph = graph_for(c)
    failing = {graph.nodes[0].node_id}
    report = AutomatedExecutionCoordinator().execute(
        campaign=c,
        graph=graph,
        dispatcher=SelectiveFailureDispatcher(failing),
    )
    first = report.outcomes[0]
    assert first.status == ExecutionStatus.FAILED
    assert len(first.attempts) == 1


def test_fail_fast_skips_later_waves():
    c = campaign(
        deterministic_order=True,
        failure_policy=FailurePolicy.FAIL_FAST,
        retries=0,
        max_failures=10,
    )
    graph = graph_for(c)
    failing = {graph.nodes[0].node_id}

    report = AutomatedExecutionCoordinator().execute(
        campaign=c,
        graph=graph,
        dispatcher=SelectiveFailureDispatcher(failing),
    )

    assert report.failed_count == 1
    assert report.skipped_count == 3


def test_dependency_failure_blocks_next_node():
    c = campaign(
        deterministic_order=True,
        failure_policy=FailurePolicy.CONTINUE,
        retries=0,
        max_failures=10,
    )
    graph = graph_for(c)
    failing = {graph.nodes[0].node_id}

    report = AutomatedExecutionCoordinator().execute(
        campaign=c,
        graph=graph,
        dispatcher=SelectiveFailureDispatcher(failing),
    )

    assert report.outcomes[1].status == ExecutionStatus.BLOCKED


def test_blocked_outcome_has_predecessor():
    c = campaign(
        deterministic_order=True,
        failure_policy=FailurePolicy.CONTINUE,
        retries=0,
        max_failures=10,
    )
    graph = graph_for(c)
    failing = {graph.nodes[0].node_id}

    report = AutomatedExecutionCoordinator().execute(
        campaign=c,
        graph=graph,
        dispatcher=SelectiveFailureDispatcher(failing),
    )

    assert report.outcomes[1].blocked_by == (
        graph.nodes[0].node_id,
    )


def test_max_failures_halts_future_waves():
    c = campaign(
        deterministic_order=False,
        concurrency=1,
        failure_policy=FailurePolicy.CONTINUE,
        retries=0,
        max_failures=0,
    )
    graph = graph_for(c)
    failing = {graph.nodes[0].node_id}

    report = AutomatedExecutionCoordinator().execute(
        campaign=c,
        graph=graph,
        dispatcher=SelectiveFailureDispatcher(failing),
    )

    assert report.failed_count == 1
    assert report.skipped_count == 3


def test_failure_under_budget_continues():
    c = campaign(
        deterministic_order=False,
        concurrency=1,
        failure_policy=FailurePolicy.CONTINUE,
        retries=0,
        max_failures=1,
    )
    graph = graph_for(c)
    failing = {graph.nodes[0].node_id}

    report = AutomatedExecutionCoordinator().execute(
        campaign=c,
        graph=graph,
        dispatcher=SelectiveFailureDispatcher(failing),
    )

    assert report.failed_count == 1
    assert report.succeeded_count == 3


def test_graph_campaign_id_mismatch_rejected():
    c = campaign()
    graph = replace(
        graph_for(c),
        campaign_id="OTHER",
    )
    with pytest.raises(ValidationError):
        AutomatedExecutionCoordinator().execute(
            campaign=c,
            graph=graph,
            dispatcher=SuccessDispatcher(),
        )


def test_graph_campaign_sha_mismatch_rejected():
    c = campaign()
    graph = replace(
        graph_for(c),
        campaign_sha256="f" * 64,
    )
    with pytest.raises(ValidationError):
        AutomatedExecutionCoordinator().execute(
            campaign=c,
            graph=graph,
            dispatcher=SuccessDispatcher(),
        )


def test_dispatch_result_count_mismatch_rejected():
    c = campaign()
    graph = graph_for(c)
    dispatcher = CallableWaveDispatcher(
        lambda requests: (),
    )
    with pytest.raises(ValidationError):
        AutomatedExecutionCoordinator().execute(
            campaign=c,
            graph=graph,
            dispatcher=dispatcher,
        )


def test_dispatch_unknown_node_rejected():
    c = campaign()
    graph = graph_for(c)

    def fn(requests):
        results = [
            success_result(request)
            for request in requests
        ]
        first = results[0]
        results[0] = replace(
            first,
            node_id="UNKNOWN",
        )
        return results

    with pytest.raises(ValidationError):
        AutomatedExecutionCoordinator().execute(
            campaign=c,
            graph=graph,
            dispatcher=CallableWaveDispatcher(fn),
        )


def test_dispatch_duplicate_node_rejected():
    c = campaign()
    graph = graph_for(c)

    def fn(requests):
        if len(requests) == 1:
            return (success_result(requests[0]),)
        first = success_result(requests[0])
        return (first, first)

    with pytest.raises(ValidationError):
        AutomatedExecutionCoordinator().execute(
            campaign=c,
            graph=graph,
            dispatcher=CallableWaveDispatcher(fn),
        )


def test_dispatch_run_id_mismatch_rejected():
    c = campaign()
    graph = graph_for(c)

    def fn(requests):
        results = [
            success_result(request)
            for request in requests
        ]
        results[0] = replace(
            results[0],
            run_id="OTHER",
        )
        return results

    with pytest.raises(ValidationError):
        AutomatedExecutionCoordinator().execute(
            campaign=c,
            graph=graph,
            dispatcher=CallableWaveDispatcher(fn),
        )


def test_dispatch_attempt_mismatch_rejected():
    c = campaign()
    graph = graph_for(c)

    def fn(requests):
        results = [
            success_result(request)
            for request in requests
        ]
        results[0] = replace(
            results[0],
            attempt=99,
        )
        return results

    with pytest.raises(ValidationError):
        AutomatedExecutionCoordinator().execute(
            campaign=c,
            graph=graph,
            dispatcher=CallableWaveDispatcher(fn),
        )


def test_report_graph_sha_matches():
    c = campaign()
    graph = graph_for(c)
    report = AutomatedExecutionCoordinator().execute(
        campaign=c,
        graph=graph,
        dispatcher=SuccessDispatcher(),
    )
    assert report.graph_sha256 == graph.graph_sha256


def test_report_campaign_sha_matches():
    c = campaign()
    graph = graph_for(c)
    report = AutomatedExecutionCoordinator().execute(
        campaign=c,
        graph=graph,
        dispatcher=SuccessDispatcher(),
    )
    assert report.campaign_sha256 == graph.campaign_sha256


def test_success_outcome_terminal_sha():
    c = campaign()
    report = AutomatedExecutionCoordinator().execute(
        campaign=c,
        graph=graph_for(c),
        dispatcher=SuccessDispatcher(),
    )
    assert all(
        x.terminal_result_sha256 == "b" * 64
        for x in report.outcomes
    )


def test_failed_outcome_has_no_terminal_sha():
    c = campaign(
        failure_policy=FailurePolicy.CONTINUE,
        retries=0,
        max_failures=10,
    )
    graph = graph_for(c)
    failing = {graph.nodes[0].node_id}
    report = AutomatedExecutionCoordinator().execute(
        campaign=c,
        graph=graph,
        dispatcher=SelectiveFailureDispatcher(failing),
    )
    assert report.outcomes[0].terminal_result_sha256 is None


def test_outcome_sha():
    c = campaign()
    report = AutomatedExecutionCoordinator().execute(
        campaign=c,
        graph=graph_for(c),
        dispatcher=SuccessDispatcher(),
    )
    assert all(
        len(x.outcome_sha256) == 64
        for x in report.outcomes
    )


def test_retry_attempt_numbers():
    c = campaign(
        failure_policy=FailurePolicy.RETRY,
        retries=1,
    )
    report = AutomatedExecutionCoordinator().execute(
        campaign=c,
        graph=graph_for(c),
        dispatcher=FirstAttemptFailureDispatcher(),
    )
    assert all(
        [a.attempt for a in x.attempts] == [1, 2]
        for x in report.outcomes
    )


def test_dispatch_metadata_order_canonical():
    a = DispatchResult(
        "N", "R", 1,
        AttemptStatus.SUCCEEDED,
        result_sha256="b" * 64,
        metadata={"b": 2, "a": 1},
    )
    b = DispatchResult(
        "N", "R", 1,
        AttemptStatus.SUCCEEDED,
        result_sha256="b" * 64,
        metadata={"a": 1, "b": 2},
    )
    assert a.dispatch_sha256 == b.dispatch_sha256


def test_report_to_dict():
    c = campaign()
    report = AutomatedExecutionCoordinator().execute(
        campaign=c,
        graph=graph_for(c),
        dispatcher=SuccessDispatcher(),
    )
    payload = report.to_dict()
    assert payload["schema_version"] == "k3.0"
    assert payload["complete"] is True


def test_report_rejects_bad_counts():
    c = campaign()
    report = AutomatedExecutionCoordinator().execute(
        campaign=c,
        graph=graph_for(c),
        dispatcher=SuccessDispatcher(),
    )
    with pytest.raises(ValidationError):
        replace(
            report,
            succeeded_count=0,
        )


def test_dispatcher_must_have_dispatch_wave():
    c = campaign()
    with pytest.raises(ValidationError):
        AutomatedExecutionCoordinator().execute(
            campaign=c,
            graph=graph_for(c),
            dispatcher=object(),
        )


def test_physical_completion_order_does_not_change_outcomes():
    c = campaign()
    graph = graph_for(c)

    forward = AutomatedExecutionCoordinator().execute(
        campaign=c,
        graph=graph,
        dispatcher=SuccessDispatcher(reverse=False),
    )
    reverse = AutomatedExecutionCoordinator().execute(
        campaign=c,
        graph=graph,
        dispatcher=SuccessDispatcher(reverse=True),
    )

    assert [
        x.to_dict()
        for x in forward.outcomes
    ] == [
        x.to_dict()
        for x in reverse.outcomes
    ]


def test_runtime_binding_propagated_to_request():
    c = campaign()
    graph = graph_for(c)
    captured = []

    def fn(requests):
        captured.extend(requests)
        return tuple(
            success_result(request)
            for request in requests
        )

    AutomatedExecutionCoordinator().execute(
        campaign=c,
        graph=graph,
        dispatcher=CallableWaveDispatcher(fn),
    )

    first_request = captured[0]
    first_node = graph.nodes[0]

    assert first_request.runtime_id == first_node.runtime_binding.runtime_id
    assert first_request.handler == first_node.runtime_binding.handler


def test_provider_model_propagated_to_request():
    c = campaign()
    graph = graph_for(c)
    captured = []

    def fn(requests):
        captured.extend(requests)
        return tuple(
            success_result(request)
            for request in requests
        )

    AutomatedExecutionCoordinator().execute(
        campaign=c,
        graph=graph,
        dispatcher=CallableWaveDispatcher(fn),
    )

    assert {
        (r.provider_id, r.model_id)
        for r in captured
    } == {
        ("provider-a", "model-a"),
        ("provider-b", "model-b"),
    }


def test_retry_only_pending_nodes():
    c = campaign(
        failure_policy=FailurePolicy.RETRY,
        retries=1,
    )
    graph = graph_for(c)
    first_node = graph.nodes[0].node_id
    calls = []

    def fn(requests):
        calls.append(tuple(r.node_id for r in requests))
        results = []
        for request in requests:
            if request.node_id == first_node and request.attempt == 1:
                results.append(
                    DispatchResult(
                        request.node_id,
                        request.run_id,
                        request.attempt,
                        AttemptStatus.FAILED,
                        error_type="Transient",
                    )
                )
            else:
                results.append(success_result(request))
        return tuple(results)

    report = AutomatedExecutionCoordinator().execute(
        campaign=c,
        graph=graph,
        dispatcher=CallableWaveDispatcher(fn),
    )

    assert report.succeeded_count == 4
    assert any(
        call == (first_node,)
        for call in calls
    )


def test_failed_attempt_reason_preserved():
    c = campaign(
        failure_policy=FailurePolicy.CONTINUE,
        retries=0,
        max_failures=10,
    )
    graph = graph_for(c)
    failing = {graph.nodes[0].node_id}
    report = AutomatedExecutionCoordinator().execute(
        campaign=c,
        graph=graph,
        dispatcher=SelectiveFailureDispatcher(failing),
    )
    assert report.outcomes[0].reason == "fatal"


def test_serial_success_dependencies_respected():
    c = campaign(
        deterministic_order=True,
        failure_policy=FailurePolicy.CONTINUE,
        retries=0,
    )
    report = AutomatedExecutionCoordinator().execute(
        campaign=c,
        graph=graph_for(c),
        dispatcher=SuccessDispatcher(),
    )
    assert report.succeeded_count == 4


def test_empty_attempts_allowed_for_skipped():
    c = campaign(
        deterministic_order=True,
        failure_policy=FailurePolicy.FAIL_FAST,
        retries=0,
        max_failures=10,
    )
    graph = graph_for(c)
    report = AutomatedExecutionCoordinator().execute(
        campaign=c,
        graph=graph,
        dispatcher=SelectiveFailureDispatcher(
            {graph.nodes[0].node_id}
        ),
    )
    assert report.outcomes[-1].attempts == ()


def test_report_deterministic_repeat():
    c = campaign()
    graph = graph_for(c)
    a = AutomatedExecutionCoordinator().execute(
        campaign=c,
        graph=graph,
        dispatcher=SuccessDispatcher(reverse=True),
    )
    b = AutomatedExecutionCoordinator().execute(
        campaign=c,
        graph=graph,
        dispatcher=SuccessDispatcher(reverse=True),
    )
    assert a.report_sha256 == b.report_sha256
