from __future__ import annotations

from collections import defaultdict, deque

from kernel.exceptions import ValidationError
from scientific_campaign.identity import sha256_json

from .provenance_contracts import (
    ProvenanceQueryResult,
    ScientificDiscoveryProvenanceGraph,
    ScientificLineageEdge,
    ScientificLineageNode,
)
from .provenance_validation import validate_provenance_graph


class ScientificDiscoveryProvenanceGraphBuilder:
    def build(
        self,
        *,
        program_id: str,
        program_sha256: str,
        nodes: tuple[ScientificLineageNode, ...],
        edges: tuple[ScientificLineageEdge, ...],
        graph_id: str | None = None,
    ) -> ScientificDiscoveryProvenanceGraph:
        graph = ScientificDiscoveryProvenanceGraph(
            graph_id=(
                graph_id.strip()
                if isinstance(graph_id, str) and graph_id.strip()
                else "DISCOVERY-PROVENANCE-" + sha256_json(
                    {
                        "program_id": program_id,
                        "program_sha256": program_sha256.lower(),
                        "node_sha256s": sorted(x.node_sha256 for x in nodes),
                        "edge_sha256s": sorted(x.edge_sha256 for x in edges),
                    }
                )[:20].upper()
            ),
            program_id=program_id,
            program_sha256=program_sha256,
            nodes=tuple(nodes),
            edges=tuple(edges),
        )
        validate_provenance_graph(graph)
        return graph


class ScientificDiscoveryProvenanceQueryEngine:
    def ancestors(
        self,
        graph: ScientificDiscoveryProvenanceGraph,
        node_id: str,
    ) -> ProvenanceQueryResult:
        return self._walk(graph, node_id, reverse=True)

    def descendants(
        self,
        graph: ScientificDiscoveryProvenanceGraph,
        node_id: str,
    ) -> ProvenanceQueryResult:
        return self._walk(graph, node_id, reverse=False)

    def _walk(
        self,
        graph: ScientificDiscoveryProvenanceGraph,
        node_id: str,
        *,
        reverse: bool,
    ) -> ProvenanceQueryResult:
        validate_provenance_graph(graph)
        node_ids = {x.node_id for x in graph.nodes}
        if node_id not in node_ids:
            raise ValidationError("query start node is unknown.")

        adjacency = defaultdict(list)
        for edge in graph.edges:
            source = edge.target_node_id if reverse else edge.source_node_id
            target = edge.source_node_id if reverse else edge.target_node_id
            adjacency[source].append(target)

        seen = set()
        queue = deque(sorted(adjacency[node_id]))
        while queue:
            current = queue.popleft()
            if current in seen:
                continue
            seen.add(current)
            for nxt in sorted(adjacency[current]):
                if nxt not in seen:
                    queue.append(nxt)

        direction = "ancestors" if reverse else "descendants"
        query_seed = {
            "graph_sha256": graph.graph_sha256,
            "start_node_id": node_id,
            "direction": direction,
            "node_ids": sorted(seen),
        }
        return ProvenanceQueryResult(
            query_id="PROVENANCE-QUERY-" + sha256_json(query_seed)[:20].upper(),
            graph_sha256=graph.graph_sha256,
            start_node_id=node_id,
            direction=direction,
            node_ids=tuple(seen),
        )
