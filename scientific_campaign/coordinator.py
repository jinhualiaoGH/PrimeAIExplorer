from __future__ import annotations

from collections import defaultdict

from kernel.exceptions import ValidationError

from .contracts import (
    FailurePolicy,
    ScientificCampaignDefinition,
)
from .dispatch import CampaignWaveDispatcher
from .execution_contracts import (
    AttemptStatus,
    DispatchResult,
    ExecutionRequest,
    ExecutionStatus,
    NodeExecutionOutcome,
)
from .execution_report import CampaignExecutionReport
from .identity import campaign_sha256
from .run_graph import CampaignRunGraph


class AutomatedExecutionCoordinator:
    def execute(
        self,
        *,
        campaign: ScientificCampaignDefinition,
        graph: CampaignRunGraph,
        dispatcher: CampaignWaveDispatcher,
    ) -> CampaignExecutionReport:
        if not isinstance(campaign, ScientificCampaignDefinition):
            raise ValidationError(
                "campaign must be ScientificCampaignDefinition."
            )
        if not isinstance(graph, CampaignRunGraph):
            raise ValidationError(
                "graph must be CampaignRunGraph."
            )
        if not hasattr(dispatcher, "dispatch_wave"):
            raise ValidationError(
                "dispatcher must implement dispatch_wave."
            )

        expected_campaign_sha = campaign_sha256(campaign)

        if graph.campaign_id != campaign.campaign_id:
            raise ValidationError(
                "graph/campaign ID mismatch."
            )
        if graph.campaign_sha256 != expected_campaign_sha:
            raise ValidationError(
                "graph/campaign SHA mismatch."
            )

        nodes = {
            node.node_id: node
            for node in graph.nodes
        }
        wave_by_node = {
            node_id: wave.wave_index
            for wave in graph.execution_waves
            for node_id in wave.node_ids
        }
        predecessors: dict[str, set[str]] = defaultdict(set)

        for dependency in graph.dependencies:
            predecessors[dependency.downstream_node_id].add(
                dependency.upstream_node_id
            )

        outcomes: dict[str, NodeExecutionOutcome] = {}
        failures = 0
        halt = False

        for wave in graph.execution_waves:
            wave_node_ids = tuple(
                sorted(
                    wave.node_ids,
                    key=lambda node_id: (
                        nodes[node_id].ordinal,
                        node_id,
                    ),
                )
            )

            dispatchable = []

            for node_id in wave_node_ids:
                node = nodes[node_id]

                if halt:
                    outcomes[node_id] = self._terminal_without_dispatch(
                        node=node,
                        wave_index=wave.wave_index,
                        status=ExecutionStatus.SKIPPED,
                        reason="campaign halted by failure policy",
                    )
                    continue

                blocking = tuple(
                    sorted(
                        predecessor
                        for predecessor in predecessors[node_id]
                        if predecessor in outcomes
                        and outcomes[predecessor].status
                        != ExecutionStatus.SUCCEEDED
                    )
                )

                unresolved = tuple(
                    sorted(
                        predecessor
                        for predecessor in predecessors[node_id]
                        if predecessor not in outcomes
                    )
                )

                if unresolved:
                    raise ValidationError(
                        "execution wave violates dependency ordering."
                    )

                if blocking:
                    outcomes[node_id] = self._terminal_without_dispatch(
                        node=node,
                        wave_index=wave.wave_index,
                        status=ExecutionStatus.BLOCKED,
                        blocked_by=blocking,
                        reason="upstream dependency did not succeed",
                    )
                    continue

                dispatchable.append(node)

            if not dispatchable:
                continue

            attempt_history: dict[str, list[DispatchResult]] = {
                node.node_id: []
                for node in dispatchable
            }
            pending = {
                node.node_id: node
                for node in dispatchable
            }

            max_attempts = (
                1 + campaign.budget.max_retries_per_run
                if campaign.execution_policy.failure_policy
                == FailurePolicy.RETRY
                else 1
            )

            for attempt in range(1, max_attempts + 1):
                if not pending:
                    break

                requests = tuple(
                    self._request(
                        node=pending[node_id],
                        attempt=attempt,
                    )
                    for node_id in sorted(
                        pending,
                        key=lambda item: (
                            pending[item].ordinal,
                            item,
                        ),
                    )
                )

                raw_results = tuple(
                    dispatcher.dispatch_wave(requests)
                )

                results = self._validate_dispatch_results(
                    requests=requests,
                    results=raw_results,
                )

                next_pending = {}

                for node_id in sorted(
                    pending,
                    key=lambda item: (
                        pending[item].ordinal,
                        item,
                    ),
                ):
                    node = pending[node_id]
                    result = results[node_id]
                    attempt_history[node_id].append(result)

                    if result.status == AttemptStatus.SUCCEEDED:
                        outcomes[node_id] = NodeExecutionOutcome(
                            node_id=node.node_id,
                            run_id=node.run_id,
                            ordinal=node.ordinal,
                            wave_index=wave.wave_index,
                            status=ExecutionStatus.SUCCEEDED,
                            attempts=tuple(attempt_history[node_id]),
                            terminal_result_sha256=result.result_sha256,
                        )
                    elif attempt < max_attempts:
                        next_pending[node_id] = node
                    else:
                        outcomes[node_id] = NodeExecutionOutcome(
                            node_id=node.node_id,
                            run_id=node.run_id,
                            ordinal=node.ordinal,
                            wave_index=wave.wave_index,
                            status=ExecutionStatus.FAILED,
                            attempts=tuple(attempt_history[node_id]),
                            reason=result.error_message or result.error_type,
                        )
                        failures += 1

                pending = next_pending

            if failures:
                if campaign.execution_policy.failure_policy == FailurePolicy.FAIL_FAST:
                    halt = True
                elif failures > campaign.budget.max_failures:
                    halt = True

        # Any nodes not visited because of unusual wave construction are invalid.
        if set(outcomes) != set(nodes):
            missing = sorted(set(nodes) - set(outcomes))
            raise ValidationError(
                "execution did not produce terminal outcomes for all graph nodes: "
                + ", ".join(missing)
            )

        ordered = tuple(
            outcomes[node.node_id]
            for node in graph.nodes
        )

        return CampaignExecutionReport(
            campaign_id=campaign.campaign_id,
            campaign_sha256=expected_campaign_sha,
            graph_sha256=graph.graph_sha256,
            outcomes=ordered,
            succeeded_count=sum(
                item.status == ExecutionStatus.SUCCEEDED
                for item in ordered
            ),
            failed_count=sum(
                item.status == ExecutionStatus.FAILED
                for item in ordered
            ),
            blocked_count=sum(
                item.status == ExecutionStatus.BLOCKED
                for item in ordered
            ),
            skipped_count=sum(
                item.status == ExecutionStatus.SKIPPED
                for item in ordered
            ),
        )

    @staticmethod
    def _request(
        *,
        node,
        attempt: int,
    ) -> ExecutionRequest:
        binding = node.runtime_binding
        return ExecutionRequest(
            node_id=node.node_id,
            run_id=node.run_id,
            campaign_sha256=node.campaign_sha256,
            input_id=node.input_id,
            target_id=node.target_id,
            provider_id=binding.provider_id,
            model_id=binding.model_id,
            runtime_id=binding.runtime_id,
            handler=binding.handler,
            attempt=attempt,
        )

    @staticmethod
    def _validate_dispatch_results(
        *,
        requests: tuple[ExecutionRequest, ...],
        results: tuple[DispatchResult, ...],
    ) -> dict[str, DispatchResult]:
        expected = {
            request.node_id: request
            for request in requests
        }

        if len(results) != len(expected):
            raise ValidationError(
                "dispatcher must return exactly one result per request."
            )

        by_node = {}

        for result in results:
            if not isinstance(result, DispatchResult):
                raise ValidationError(
                    "dispatcher returned a non-DispatchResult value."
                )
            if result.node_id not in expected:
                raise ValidationError(
                    "dispatcher returned result for unknown node."
                )
            if result.node_id in by_node:
                raise ValidationError(
                    "dispatcher returned duplicate node result."
                )

            request = expected[result.node_id]

            if result.run_id != request.run_id:
                raise ValidationError(
                    "dispatcher result run ID mismatch."
                )
            if result.attempt != request.attempt:
                raise ValidationError(
                    "dispatcher result attempt mismatch."
                )

            by_node[result.node_id] = result

        if set(by_node) != set(expected):
            raise ValidationError(
                "dispatcher result inventory does not match request inventory."
            )

        return by_node

    @staticmethod
    def _terminal_without_dispatch(
        *,
        node,
        wave_index: int,
        status: ExecutionStatus,
        blocked_by: tuple[str, ...] = (),
        reason: str | None = None,
    ) -> NodeExecutionOutcome:
        return NodeExecutionOutcome(
            node_id=node.node_id,
            run_id=node.run_id,
            ordinal=node.ordinal,
            wave_index=wave_index,
            status=status,
            attempts=(),
            blocked_by=blocked_by,
            reason=reason,
        )
