from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from kernel.exceptions import ValidationError

from .graph_contracts import (
    CampaignDependency,
    CampaignRunNode,
    ExecutionWave,
)
from .identity import sha256_json


@dataclass(frozen=True, slots=True)
class CampaignRunGraph:
    campaign_id: str
    campaign_sha256: str
    plan_sha256: str
    nodes: tuple[CampaignRunNode, ...]
    dependencies: tuple[CampaignDependency, ...]
    execution_waves: tuple[ExecutionWave, ...]

    def __post_init__(self) -> None:
        nodes = tuple(
            sorted(
                self.nodes,
                key=lambda item: (item.ordinal, item.node_id),
            )
        )
        dependencies = tuple(
            sorted(
                self.dependencies,
                key=lambda item: (
                    item.upstream_node_id,
                    item.downstream_node_id,
                    item.kind.value,
                    item.reason,
                ),
            )
        )
        waves = tuple(
            sorted(
                self.execution_waves,
                key=lambda item: item.wave_index,
            )
        )

        if not nodes:
            raise ValidationError("campaign run graph requires nodes.")

        node_ids = [item.node_id for item in nodes]
        if len(node_ids) != len(set(node_ids)):
            raise ValidationError("campaign run graph node IDs must be unique.")

        run_ids = [item.run_id for item in nodes]
        if len(run_ids) != len(set(run_ids)):
            raise ValidationError("campaign run graph run IDs must be unique.")

        node_id_set = set(node_ids)

        for dependency in dependencies:
            if dependency.upstream_node_id not in node_id_set:
                raise ValidationError(
                    "dependency references unknown upstream node."
                )
            if dependency.downstream_node_id not in node_id_set:
                raise ValidationError(
                    "dependency references unknown downstream node."
                )

        wave_nodes = [
            node_id
            for wave in waves
            for node_id in wave.node_ids
        ]

        if set(wave_nodes) != node_id_set:
            raise ValidationError(
                "execution waves must cover every graph node exactly once."
            )

        if len(wave_nodes) != len(set(wave_nodes)):
            raise ValidationError(
                "a graph node cannot appear in multiple execution waves."
            )

        self._validate_acyclic(
            node_ids=node_ids,
            dependencies=dependencies,
        )

        object.__setattr__(self, "nodes", nodes)
        object.__setattr__(self, "dependencies", dependencies)
        object.__setattr__(self, "execution_waves", waves)

    @staticmethod
    def _validate_acyclic(
        *,
        node_ids: list[str],
        dependencies: tuple[CampaignDependency, ...],
    ) -> None:
        incoming = {
            node_id: 0
            for node_id in node_ids
        }
        outgoing = {
            node_id: []
            for node_id in node_ids
        }

        for dependency in dependencies:
            incoming[dependency.downstream_node_id] += 1
            outgoing[dependency.upstream_node_id].append(
                dependency.downstream_node_id
            )

        ready = sorted(
            node_id
            for node_id, degree in incoming.items()
            if degree == 0
        )

        visited = 0

        while ready:
            current = ready.pop(0)
            visited += 1

            for downstream in sorted(outgoing[current]):
                incoming[downstream] -= 1
                if incoming[downstream] == 0:
                    ready.append(downstream)
                    ready.sort()

        if visited != len(node_ids):
            raise ValidationError("campaign run graph contains a cycle.")

    def identity_payload(self) -> dict[str, Any]:
        return {
            "schema_version": "k2.0",
            "campaign_id": self.campaign_id,
            "campaign_sha256": self.campaign_sha256,
            "plan_sha256": self.plan_sha256,
            "nodes": [
                item.to_dict()
                for item in self.nodes
            ],
            "dependencies": [
                item.to_dict()
                for item in self.dependencies
            ],
            "execution_waves": [
                item.to_dict()
                for item in self.execution_waves
            ],
        }

    @property
    def graph_sha256(self) -> str:
        return sha256_json(self.identity_payload())

    def to_dict(self) -> dict[str, Any]:
        payload = self.identity_payload()
        payload["graph_sha256"] = self.graph_sha256
        return payload
