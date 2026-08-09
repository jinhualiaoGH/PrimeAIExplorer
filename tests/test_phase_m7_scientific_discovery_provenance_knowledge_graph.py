from dataclasses import replace

import pytest

from kernel.exceptions import ValidationError
from scientific_discovery import (
    DiscoveryArtifactKind,
    LineageRelation,
    ScientificDiscoveryProvenanceGraph,
    ScientificDiscoveryProvenanceGraphBuilder,
    ScientificDiscoveryProvenanceQueryEngine,
    ScientificLineageEdge,
    ScientificLineageNode,
    validate_provenance_graph,
)


def node(node_id, kind, digest_char, label=None):
    return ScientificLineageNode(
        node_id=node_id,
        artifact_kind=kind,
        artifact_id=f"ART-{node_id}",
        artifact_sha256=digest_char * 64,
        label=label or node_id,
    )


def edge(edge_id, source, target, relation=LineageRelation.DERIVED_FROM):
    return ScientificLineageEdge(
        edge_id=edge_id,
        source_node_id=source,
        target_node_id=target,
        relation=relation,
    )


def graph():
    nodes = (
        node("OBS", DiscoveryArtifactKind.OBSERVATION, "a"),
        node("CAND", DiscoveryArtifactKind.CANDIDATE, "b"),
        node("RANK", DiscoveryArtifactKind.RANKING, "c"),
        node("HYP", DiscoveryArtifactKind.HYPOTHESIS, "d"),
        node("DESIGN", DiscoveryArtifactKind.EXPERIMENT_DESIGN, "e"),
        node("EXEC", DiscoveryArtifactKind.EXECUTION_RESULT, "f"),
        node("EVID", DiscoveryArtifactKind.EVIDENCE, "1"),
        node("EVOL", DiscoveryArtifactKind.HYPOTHESIS_EVOLUTION, "2"),
    )
    edges = (
        edge("E1", "OBS", "CAND"),
        edge("E2", "CAND", "RANK", LineageRelation.RANKS),
        edge("E3", "RANK", "HYP", LineageRelation.GENERATES),
        edge("E4", "HYP", "DESIGN", LineageRelation.DESIGNS_TEST_FOR),
        edge("E5", "DESIGN", "EXEC", LineageRelation.EXECUTES),
        edge("E6", "EXEC", "EVID", LineageRelation.PRODUCES),
        edge("E7", "EVID", "EVOL", LineageRelation.UPDATES),
    )
    return ScientificDiscoveryProvenanceGraphBuilder().build(
        program_id="PROGRAM-M7",
        program_sha256="f" * 64,
        nodes=nodes,
        edges=edges,
    )


def test_node_sha():
    assert len(node("N", DiscoveryArtifactKind.CANDIDATE, "a").node_sha256) == 64


def test_edge_sha():
    assert len(edge("E", "A", "B").edge_sha256) == 64


def test_self_loop_rejected():
    with pytest.raises(ValidationError):
        edge("E", "A", "A")


def test_graph_sha():
    assert len(graph().graph_sha256) == 64


def test_graph_has_eight_nodes():
    assert len(graph().nodes) == 8


def test_graph_has_seven_edges():
    assert len(graph().edges) == 7


def test_unknown_source_rejected():
    g = graph()
    bad = ScientificDiscoveryProvenanceGraph(
        graph_id="BAD",
        program_id=g.program_id,
        program_sha256=g.program_sha256,
        nodes=g.nodes,
        edges=g.edges + (edge("BAD", "UNKNOWN", "OBS"),),
    )
    with pytest.raises(ValidationError):
        validate_provenance_graph(bad)


def test_unknown_target_rejected():
    g = graph()
    bad = ScientificDiscoveryProvenanceGraph(
        graph_id="BAD",
        program_id=g.program_id,
        program_sha256=g.program_sha256,
        nodes=g.nodes,
        edges=g.edges + (edge("BAD", "OBS", "UNKNOWN"),),
    )
    with pytest.raises(ValidationError):
        validate_provenance_graph(bad)


def test_cycle_rejected():
    g = graph()
    with pytest.raises(ValidationError):
        ScientificDiscoveryProvenanceGraphBuilder().build(
            program_id=g.program_id,
            program_sha256=g.program_sha256,
            nodes=g.nodes,
            edges=g.edges + (edge("CYCLE", "EVOL", "OBS"),),
        )


def test_duplicate_node_id_rejected():
    n1 = node("SAME", DiscoveryArtifactKind.CANDIDATE, "a")
    n2 = node("SAME", DiscoveryArtifactKind.RANKING, "b")
    with pytest.raises(ValidationError):
        ScientificDiscoveryProvenanceGraph(
            "G", "P", "f" * 64, (n1, n2), ()
        )


def test_duplicate_scientific_node_identity_rejected():
    n1 = node("A", DiscoveryArtifactKind.CANDIDATE, "a", "same")
    n2 = replace(n1, node_id="B", artifact_id="OTHER")
    with pytest.raises(ValidationError):
        ScientificDiscoveryProvenanceGraph(
            "G", "P", "f" * 64, (n1, n2), ()
        )


def test_duplicate_edge_id_rejected():
    n1 = node("A", DiscoveryArtifactKind.CANDIDATE, "a")
    n2 = node("B", DiscoveryArtifactKind.RANKING, "b")
    e1 = edge("SAME", "A", "B")
    e2 = edge("SAME", "B", "A")
    with pytest.raises(ValidationError):
        ScientificDiscoveryProvenanceGraph(
            "G", "P", "f" * 64, (n1, n2), (e1, e2)
        )


def test_order_invariant():
    g = graph()
    z = ScientificDiscoveryProvenanceGraphBuilder().build(
        program_id=g.program_id,
        program_sha256=g.program_sha256,
        nodes=tuple(reversed(g.nodes)),
        edges=tuple(reversed(g.edges)),
    )
    assert z.graph_sha256 == g.graph_sha256


def test_custom_graph_id_not_identity():
    g = graph()
    z = ScientificDiscoveryProvenanceGraphBuilder().build(
        program_id=g.program_id,
        program_sha256=g.program_sha256,
        nodes=g.nodes,
        edges=g.edges,
        graph_id="OTHER",
    )
    assert z.graph_sha256 == g.graph_sha256


def test_ancestors_of_evolution():
    g = graph()
    q = ScientificDiscoveryProvenanceQueryEngine().ancestors(g, "EVOL")
    assert set(q.node_ids) == {"OBS", "CAND", "RANK", "HYP", "DESIGN", "EXEC", "EVID"}


def test_descendants_of_observation():
    g = graph()
    q = ScientificDiscoveryProvenanceQueryEngine().descendants(g, "OBS")
    assert set(q.node_ids) == {"CAND", "RANK", "HYP", "DESIGN", "EXEC", "EVID", "EVOL"}


def test_query_sha():
    q = ScientificDiscoveryProvenanceQueryEngine().ancestors(graph(), "EVOL")
    assert len(q.query_sha256) == 64


def test_query_unknown_node_rejected():
    with pytest.raises(ValidationError):
        ScientificDiscoveryProvenanceQueryEngine().ancestors(graph(), "UNKNOWN")


def test_validate_graph():
    validate_provenance_graph(graph())


def test_graph_to_dict_contains_sha():
    g = graph()
    assert g.to_dict()["graph_sha256"] == g.graph_sha256


def test_node_external_id_not_scientific_identity():
    n = node("A", DiscoveryArtifactKind.CANDIDATE, "a")
    z = replace(n, node_id="B", artifact_id="DIFFERENT")
    assert n.node_sha256 == z.node_sha256


def test_edge_external_id_not_identity():
    e = edge("A", "N1", "N2")
    z = replace(e, edge_id="B")
    assert e.edge_sha256 == z.edge_sha256


def test_label_affects_node_identity():
    n = node("A", DiscoveryArtifactKind.CANDIDATE, "a", "one")
    z = replace(n, label="two")
    assert n.node_sha256 != z.node_sha256


def test_relation_affects_edge_identity():
    e = edge("A", "N1", "N2", LineageRelation.DERIVED_FROM)
    z = replace(e, relation=LineageRelation.PRODUCES)
    assert e.edge_sha256 != z.edge_sha256


def test_program_identity_affects_graph():
    g = graph()
    z = ScientificDiscoveryProvenanceGraphBuilder().build(
        program_id="PROGRAM-OTHER",
        program_sha256="e" * 64,
        nodes=g.nodes,
        edges=g.edges,
    )
    assert z.graph_sha256 != g.graph_sha256


def test_empty_graph_rejected():
    with pytest.raises(ValidationError):
        ScientificDiscoveryProvenanceGraph(
            "G", "P", "f" * 64, (), ()
        )


def test_query_direction_ancestors():
    q = ScientificDiscoveryProvenanceQueryEngine().ancestors(graph(), "EVOL")
    assert q.direction == "ancestors"


def test_query_direction_descendants():
    q = ScientificDiscoveryProvenanceQueryEngine().descendants(graph(), "OBS")
    assert q.direction == "descendants"


def test_query_deterministic():
    g = graph()
    engine = ScientificDiscoveryProvenanceQueryEngine()
    assert engine.ancestors(g, "EVOL").query_sha256 == engine.ancestors(g, "EVOL").query_sha256


def test_graph_deterministic_replay():
    assert graph().graph_sha256 == graph().graph_sha256
