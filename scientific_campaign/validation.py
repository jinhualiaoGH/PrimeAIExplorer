from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from kernel.exceptions import ValidationError

from .contracts import ScientificCampaignDefinition
from .identity import campaign_sha256, sha256_json
from .planning import CampaignPlan
from .run_graph import CampaignRunGraph


@dataclass(frozen=True, slots=True)
class MaterializationAudit:
    campaign_sha256: str
    plan_sha256: str
    graph_sha256: str
    node_count: int
    dependency_count: int
    wave_count: int

    @property
    def audit_sha256(self) -> str:
        return sha256_json(self.to_dict())

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": "k2.0",
            "campaign_sha256": self.campaign_sha256,
            "plan_sha256": self.plan_sha256,
            "graph_sha256": self.graph_sha256,
            "node_count": self.node_count,
            "dependency_count": self.dependency_count,
            "wave_count": self.wave_count,
        }


def audit_materialization(
    *,
    campaign: ScientificCampaignDefinition,
    plan: CampaignPlan,
    graph: CampaignRunGraph,
) -> MaterializationAudit:
    if graph.campaign_sha256 != campaign_sha256(campaign):
        raise ValidationError("graph/campaign SHA mismatch.")
    if graph.plan_sha256 != plan.plan_sha256:
        raise ValidationError("graph/plan SHA mismatch.")
    if len(graph.nodes) != len(plan.cells):
        raise ValidationError("graph node count does not match plan cell count.")

    plan_run_ids = {
        item.run_id
        for item in plan.cells
    }
    graph_run_ids = {
        item.run_id
        for item in graph.nodes
    }

    if plan_run_ids != graph_run_ids:
        raise ValidationError(
            "graph run inventory does not match campaign plan."
        )

    return MaterializationAudit(
        campaign_sha256=graph.campaign_sha256,
        plan_sha256=graph.plan_sha256,
        graph_sha256=graph.graph_sha256,
        node_count=len(graph.nodes),
        dependency_count=len(graph.dependencies),
        wave_count=len(graph.execution_waves),
    )
