from __future__ import annotations

from kernel.exceptions import ValidationError

from .contracts import ScientificCampaignDefinition
from .graph_contracts import (
    CampaignDependency,
    CampaignRunNode,
    ExecutionWave,
    RunNodeKind,
    RuntimeBinding,
)
from .identity import campaign_sha256, sha256_json
from .planning import CampaignPlan


class CampaignMaterializer:
    def materialize(
        self,
        *,
        campaign: ScientificCampaignDefinition,
        plan: CampaignPlan,
    ):
        from .run_graph import CampaignRunGraph

        if not isinstance(campaign, ScientificCampaignDefinition):
            raise ValidationError(
                "campaign must be ScientificCampaignDefinition."
            )
        if not isinstance(plan, CampaignPlan):
            raise ValidationError("plan must be CampaignPlan.")

        expected_campaign_sha = campaign_sha256(campaign)

        if plan.campaign_id != campaign.campaign_id:
            raise ValidationError("plan/campaign ID mismatch.")
        if plan.campaign_sha256 != expected_campaign_sha:
            raise ValidationError("plan/campaign SHA mismatch.")

        targets = {
            target.target_id: target
            for target in campaign.targets
        }

        nodes: list[CampaignRunNode] = []

        for cell in plan.cells:
            target = targets.get(cell.target_id)
            if target is None:
                raise ValidationError(
                    "plan references a target absent from campaign."
                )

            binding_seed = {
                "campaign_sha256": expected_campaign_sha,
                "run_id": cell.run_id,
                "provider_id": target.provider_id,
                "model_id": target.model_id,
            }

            runtime_binding = RuntimeBinding(
                runtime_id=(
                    "H-RUNTIME-"
                    + sha256_json(binding_seed)[:16].upper()
                ),
                bridge_phase="H",
                handler="campaign_execution_runtime",
                provider_id=target.provider_id,
                model_id=target.model_id,
            )

            node_seed = {
                "campaign_sha256": expected_campaign_sha,
                "run_id": cell.run_id,
                "runtime_binding_sha256":
                    runtime_binding.binding_sha256,
            }

            nodes.append(
                CampaignRunNode(
                    node_id=(
                        "NODE-"
                        + sha256_json(node_seed)[:20].upper()
                    ),
                    run_id=cell.run_id,
                    campaign_sha256=expected_campaign_sha,
                    input_id=cell.input_id,
                    target_id=cell.target_id,
                    ordinal=cell.ordinal,
                    kind=RunNodeKind.EXECUTION,
                    runtime_binding=runtime_binding,
                )
            )

        dependencies = self._build_dependencies(
            campaign=campaign,
            nodes=tuple(nodes),
        )

        waves = self._build_execution_waves(
            campaign=campaign,
            nodes=tuple(nodes),
            dependencies=dependencies,
        )

        return CampaignRunGraph(
            campaign_id=campaign.campaign_id,
            campaign_sha256=expected_campaign_sha,
            plan_sha256=plan.plan_sha256,
            nodes=tuple(nodes),
            dependencies=dependencies,
            execution_waves=waves,
        )

    @staticmethod
    def _build_dependencies(
        *,
        campaign: ScientificCampaignDefinition,
        nodes: tuple[CampaignRunNode, ...],
    ) -> tuple[CampaignDependency, ...]:
        if not campaign.execution_policy.deterministic_order:
            return ()

        ordered = tuple(
            sorted(
                nodes,
                key=lambda item: item.ordinal,
            )
        )

        return tuple(
            CampaignDependency(
                upstream_node_id=left.node_id,
                downstream_node_id=right.node_id,
                reason="deterministic-campaign-order",
            )
            for left, right in zip(
                ordered,
                ordered[1:],
            )
        )

    @staticmethod
    def _build_execution_waves(
        *,
        campaign: ScientificCampaignDefinition,
        nodes: tuple[CampaignRunNode, ...],
        dependencies: tuple[CampaignDependency, ...],
    ) -> tuple[ExecutionWave, ...]:
        ordered = tuple(
            sorted(
                nodes,
                key=lambda item: item.ordinal,
            )
        )

        if campaign.execution_policy.deterministic_order:
            return tuple(
                ExecutionWave(
                    wave_index=index,
                    node_ids=(node.node_id,),
                )
                for index, node in enumerate(
                    ordered,
                    start=1,
                )
            )

        concurrency = campaign.execution_policy.concurrency
        waves: list[ExecutionWave] = []

        for start in range(0, len(ordered), concurrency):
            group = ordered[start:start + concurrency]
            waves.append(
                ExecutionWave(
                    wave_index=len(waves) + 1,
                    node_ids=tuple(
                        node.node_id
                        for node in group
                    ),
                )
            )

        return tuple(waves)
