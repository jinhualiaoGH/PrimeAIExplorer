from __future__ import annotations

from collections import defaultdict, deque

from kernel.exceptions import ValidationError

from .provenance_contracts import ScientificDiscoveryProvenanceGraph


def validate_provenance_graph(
    graph: ScientificDiscoveryProvenanceGraph,
) -> None:
    if not isinstance(graph, ScientificDiscoveryProvenanceGraph):
        raise ValidationError("graph must be ScientificDiscoveryProvenanceGraph.")

    node_ids = {x.node_id for x in graph.nodes}
    for edge in graph.edges:
        if edge.source_node_id not in node_ids:
            raise ValidationError("lineage edge source node is unknown.")
        if edge.target_node_id not in node_ids:
            raise ValidationError("lineage edge target node is unknown.")

    adjacency = defaultdict(list)
    indegree = {node_id: 0 for node_id in node_ids}
    for edge in graph.edges:
        adjacency[edge.source_node_id].append(edge.target_node_id)
        indegree[edge.target_node_id] += 1

    queue = deque(sorted(k for k, v in indegree.items() if v == 0))
    visited = 0
    while queue:
        node = queue.popleft()
        visited += 1
        for nxt in sorted(adjacency[node]):
            indegree[nxt] -= 1
            if indegree[nxt] == 0:
                queue.append(nxt)

    if visited != len(node_ids):
        raise ValidationError("scientific provenance graph must be acyclic.")
