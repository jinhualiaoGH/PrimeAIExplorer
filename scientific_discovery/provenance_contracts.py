from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any

from kernel.exceptions import ValidationError
from scientific_campaign.identity import sha256_json


def _text(name: str, value: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"{name} must be a non-empty string.")
    return value.strip()


def _sha(name: str, value: str) -> str:
    value = _text(name, value).lower()
    if len(value) != 64 or any(c not in "0123456789abcdef" for c in value):
        raise ValidationError(
            f"{name} must be a 64-character hexadecimal digest."
        )
    return value


class DiscoveryArtifactKind(str, Enum):
    OBSERVATION = "observation"
    CANDIDATE_BATCH = "candidate_batch"
    CANDIDATE = "candidate"
    RANKING = "ranking"
    HYPOTHESIS_GENERATION = "hypothesis_generation"
    HYPOTHESIS = "hypothesis"
    COMPETITION = "competition"
    EXPERIMENT_DESIGN = "experiment_design"
    EXECUTION_PLAN = "execution_plan"
    EXECUTION_RESULT = "execution_result"
    EVIDENCE = "evidence"
    HYPOTHESIS_EVOLUTION = "hypothesis_evolution"


class LineageRelation(str, Enum):
    DERIVED_FROM = "derived_from"
    RANKS = "ranks"
    GENERATES = "generates"
    COMPETES_WITH = "competes_with"
    DESIGNS_TEST_FOR = "designs_test_for"
    EXECUTES = "executes"
    PRODUCES = "produces"
    SUPPORTS = "supports"
    UPDATES = "updates"


@dataclass(frozen=True, slots=True)
class ScientificLineageNode:
    node_id: str
    artifact_kind: DiscoveryArtifactKind
    artifact_id: str
    artifact_sha256: str
    label: str

    def __post_init__(self) -> None:
        object.__setattr__(self, "node_id", _text("node_id", self.node_id))
        if not isinstance(self.artifact_kind, DiscoveryArtifactKind):
            raise ValidationError("artifact_kind must be DiscoveryArtifactKind.")
        object.__setattr__(
            self, "artifact_id", _text("artifact_id", self.artifact_id)
        )
        object.__setattr__(
            self, "artifact_sha256", _sha("artifact_sha256", self.artifact_sha256)
        )
        object.__setattr__(self, "label", _text("label", self.label))

    def identity_payload(self) -> dict[str, Any]:
        return {
            "schema_version": "m7.0",
            "artifact_kind": self.artifact_kind.value,
            "artifact_sha256": self.artifact_sha256,
            "label": self.label,
        }

    @property
    def node_sha256(self) -> str:
        return sha256_json(self.identity_payload())

    def to_dict(self) -> dict[str, Any]:
        p = self.identity_payload()
        p["node_id"] = self.node_id
        p["artifact_id"] = self.artifact_id
        p["node_sha256"] = self.node_sha256
        return p


@dataclass(frozen=True, slots=True)
class ScientificLineageEdge:
    edge_id: str
    source_node_id: str
    target_node_id: str
    relation: LineageRelation

    def __post_init__(self) -> None:
        object.__setattr__(self, "edge_id", _text("edge_id", self.edge_id))
        object.__setattr__(
            self, "source_node_id", _text("source_node_id", self.source_node_id)
        )
        object.__setattr__(
            self, "target_node_id", _text("target_node_id", self.target_node_id)
        )
        if self.source_node_id == self.target_node_id:
            raise ValidationError("lineage edge cannot be a self-loop.")
        if not isinstance(self.relation, LineageRelation):
            raise ValidationError("relation must be LineageRelation.")

    def identity_payload(self) -> dict[str, Any]:
        return {
            "schema_version": "m7.0",
            "source_node_id": self.source_node_id,
            "target_node_id": self.target_node_id,
            "relation": self.relation.value,
        }

    @property
    def edge_sha256(self) -> str:
        return sha256_json(self.identity_payload())

    def to_dict(self) -> dict[str, Any]:
        p = self.identity_payload()
        p["edge_id"] = self.edge_id
        p["edge_sha256"] = self.edge_sha256
        return p


@dataclass(frozen=True, slots=True)
class ScientificDiscoveryProvenanceGraph:
    graph_id: str
    program_id: str
    program_sha256: str
    nodes: tuple[ScientificLineageNode, ...]
    edges: tuple[ScientificLineageEdge, ...]

    def __post_init__(self) -> None:
        object.__setattr__(self, "graph_id", _text("graph_id", self.graph_id))
        object.__setattr__(self, "program_id", _text("program_id", self.program_id))
        object.__setattr__(
            self, "program_sha256", _sha("program_sha256", self.program_sha256)
        )

        nodes = tuple(sorted(self.nodes, key=lambda x: x.node_sha256))
        edges = tuple(sorted(self.edges, key=lambda x: x.edge_sha256))
        if not nodes:
            raise ValidationError("provenance graph requires nodes.")
        if any(not isinstance(x, ScientificLineageNode) for x in nodes):
            raise ValidationError("nodes must contain ScientificLineageNode values.")
        if any(not isinstance(x, ScientificLineageEdge) for x in edges):
            raise ValidationError("edges must contain ScientificLineageEdge values.")

        node_ids = [x.node_id for x in nodes]
        if len(node_ids) != len(set(node_ids)):
            raise ValidationError("provenance node IDs must be unique.")
        node_hashes = [x.node_sha256 for x in nodes]
        if len(node_hashes) != len(set(node_hashes)):
            raise ValidationError("provenance scientific node identities must be unique.")

        edge_ids = [x.edge_id for x in edges]
        if len(edge_ids) != len(set(edge_ids)):
            raise ValidationError("provenance edge IDs must be unique.")

        object.__setattr__(self, "nodes", nodes)
        object.__setattr__(self, "edges", edges)

    def identity_payload(self) -> dict[str, Any]:
        return {
            "schema_version": "m7.0",
            "program_id": self.program_id,
            "program_sha256": self.program_sha256,
            "node_sha256s": [x.node_sha256 for x in self.nodes],
            "edge_sha256s": [x.edge_sha256 for x in self.edges],
        }

    @property
    def graph_sha256(self) -> str:
        return sha256_json(self.identity_payload())

    def to_dict(self) -> dict[str, Any]:
        p = self.identity_payload()
        p["graph_id"] = self.graph_id
        p["nodes"] = [x.to_dict() for x in self.nodes]
        p["edges"] = [x.to_dict() for x in self.edges]
        p["graph_sha256"] = self.graph_sha256
        return p


@dataclass(frozen=True, slots=True)
class ProvenanceQueryResult:
    query_id: str
    graph_sha256: str
    start_node_id: str
    direction: str
    node_ids: tuple[str, ...]

    def __post_init__(self) -> None:
        object.__setattr__(self, "query_id", _text("query_id", self.query_id))
        object.__setattr__(
            self, "graph_sha256", _sha("graph_sha256", self.graph_sha256)
        )
        object.__setattr__(
            self, "start_node_id", _text("start_node_id", self.start_node_id)
        )
        if self.direction not in ("ancestors", "descendants"):
            raise ValidationError("direction must be ancestors or descendants.")
        object.__setattr__(self, "node_ids", tuple(sorted(set(self.node_ids))))

    @property
    def query_sha256(self) -> str:
        return sha256_json(
            {
                "schema_version": "m7.0",
                "graph_sha256": self.graph_sha256,
                "start_node_id": self.start_node_id,
                "direction": self.direction,
                "node_ids": list(self.node_ids),
            }
        )
