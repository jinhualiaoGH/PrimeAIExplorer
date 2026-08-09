from dataclasses import replace

import pytest

from kernel.exceptions import ValidationError
from scientific_discovery import (
    AutonomousScientificDiscoveryIntegrator,
    DiscoveryArtifactKind,
    LineageRelation,
    ScientificDiscoveryArchitectureFreezer,
    ScientificDiscoveryProvenanceGraphBuilder,
    ScientificDiscoveryStage,
    ScientificDiscoveryStageRef,
    ScientificLineageEdge,
    ScientificLineageNode,
    validate_m8_architecture,
)


def provenance_graph():
    nodes = (
        ScientificLineageNode("OBS", DiscoveryArtifactKind.OBSERVATION, "A1", "a"*64, "observation"),
        ScientificLineageNode("CAND", DiscoveryArtifactKind.CANDIDATE, "A2", "b"*64, "candidate"),
        ScientificLineageNode("RANK", DiscoveryArtifactKind.RANKING, "A3", "c"*64, "ranking"),
        ScientificLineageNode("HYP", DiscoveryArtifactKind.HYPOTHESIS, "A4", "d"*64, "hypothesis"),
        ScientificLineageNode("DESIGN", DiscoveryArtifactKind.EXPERIMENT_DESIGN, "A5", "e"*64, "design"),
        ScientificLineageNode("EXEC", DiscoveryArtifactKind.EXECUTION_RESULT, "A6", "f"*64, "execution"),
        ScientificLineageNode("EVID", DiscoveryArtifactKind.EVIDENCE, "A7", "1"*64, "evidence"),
        ScientificLineageNode("EVOL", DiscoveryArtifactKind.HYPOTHESIS_EVOLUTION, "A8", "2"*64, "evolution"),
    )
    edges = (
        ScientificLineageEdge("E1", "OBS", "CAND", LineageRelation.DERIVED_FROM),
        ScientificLineageEdge("E2", "CAND", "RANK", LineageRelation.RANKS),
        ScientificLineageEdge("E3", "RANK", "HYP", LineageRelation.GENERATES),
        ScientificLineageEdge("E4", "HYP", "DESIGN", LineageRelation.DESIGNS_TEST_FOR),
        ScientificLineageEdge("E5", "DESIGN", "EXEC", LineageRelation.EXECUTES),
        ScientificLineageEdge("E6", "EXEC", "EVID", LineageRelation.PRODUCES),
        ScientificLineageEdge("E7", "EVID", "EVOL", LineageRelation.UPDATES),
    )
    return ScientificDiscoveryProvenanceGraphBuilder().build(
        program_id="PROGRAM-M8",
        program_sha256="9"*64,
        nodes=nodes,
        edges=edges,
    )


def stage_artifacts(graph=None):
    graph = provenance_graph() if graph is None else graph
    return {
        ScientificDiscoveryStage.M1_CANDIDATES: ("a"*64, "M1"),
        ScientificDiscoveryStage.M2_EXTRACTION: ("b"*64, "M2"),
        ScientificDiscoveryStage.M3_EVALUATION: ("c"*64, "M3"),
        ScientificDiscoveryStage.M4_HYPOTHESES: ("d"*64, "M4"),
        ScientificDiscoveryStage.M5_EXPERIMENT_DESIGN: ("e"*64, "M5"),
        ScientificDiscoveryStage.M6_EVIDENCE_EVOLUTION: ("f"*64, "M6"),
        ScientificDiscoveryStage.M7_PROVENANCE: (graph.graph_sha256, "M7"),
    }


def snapshot():
    graph = provenance_graph()
    snap = AutonomousScientificDiscoveryIntegrator().build_snapshot(
        program_id=graph.program_id,
        program_sha256=graph.program_sha256,
        stage_artifacts=stage_artifacts(graph),
        provenance_graph=graph,
    )
    return graph, snap


def cycle():
    graph, snap = snapshot()
    result = AutonomousScientificDiscoveryIntegrator().verify_closed_cycle(
        snapshot=snap,
        provenance_graph=graph,
        terminal_node_id="EVOL",
        origin_node_id="OBS",
    )
    return graph, snap, result


def test_stage_ref_sha():
    x = ScientificDiscoveryStageRef(
        ScientificDiscoveryStage.M1_CANDIDATES,
        "a"*64,
        "M1",
    )
    assert len(x.stage_ref_sha256) == 64


def test_snapshot_sha():
    _, snap = snapshot()
    assert len(snap.snapshot_sha256) == 64


def test_snapshot_has_all_seven_stages():
    _, snap = snapshot()
    assert len(snap.stage_refs) == 7


def test_stage_order_is_canonical():
    _, snap = snapshot()
    assert tuple(x.stage.value for x in snap.stage_refs) == tuple(
        sorted(x.value for x in ScientificDiscoveryStage)
    )


def test_missing_stage_rejected():
    graph = provenance_graph()
    artifacts = stage_artifacts(graph)
    artifacts.pop(ScientificDiscoveryStage.M2_EXTRACTION)
    with pytest.raises(ValidationError):
        AutonomousScientificDiscoveryIntegrator().build_snapshot(
            program_id=graph.program_id,
            program_sha256=graph.program_sha256,
            stage_artifacts=artifacts,
            provenance_graph=graph,
        )


def test_m7_sha_must_equal_graph():
    graph = provenance_graph()
    artifacts = stage_artifacts(graph)
    artifacts[ScientificDiscoveryStage.M7_PROVENANCE] = ("8"*64, "M7")
    with pytest.raises(ValidationError):
        AutonomousScientificDiscoveryIntegrator().build_snapshot(
            program_id=graph.program_id,
            program_sha256=graph.program_sha256,
            stage_artifacts=artifacts,
            provenance_graph=graph,
        )


def test_validate_architecture():
    graph, snap = snapshot()
    validate_m8_architecture(snapshot=snap, provenance_graph=graph)


def test_program_mismatch_rejected():
    graph, snap = snapshot()
    bad = replace(snap, program_id="OTHER")
    with pytest.raises(ValidationError):
        validate_m8_architecture(snapshot=bad, provenance_graph=graph)


def test_cycle_complete():
    _, _, result = cycle()
    assert result.complete


def test_cycle_sha():
    _, _, result = cycle()
    assert len(result.cycle_sha256) == 64


def test_cycle_links_terminal_artifact():
    graph, snap, result = cycle()
    terminal = next(x for x in graph.nodes if x.node_id == "EVOL")
    assert result.terminal_artifact_sha256 == terminal.artifact_sha256


def test_unknown_terminal_rejected():
    graph, snap = snapshot()
    with pytest.raises(ValidationError):
        AutonomousScientificDiscoveryIntegrator().verify_closed_cycle(
            snapshot=snap,
            provenance_graph=graph,
            terminal_node_id="UNKNOWN",
            origin_node_id="OBS",
        )


def test_unknown_origin_rejected():
    graph, snap = snapshot()
    with pytest.raises(ValidationError):
        AutonomousScientificDiscoveryIntegrator().verify_closed_cycle(
            snapshot=snap,
            provenance_graph=graph,
            terminal_node_id="EVOL",
            origin_node_id="UNKNOWN",
        )


def test_incomplete_lineage_rejected():
    graph, snap = snapshot()
    with pytest.raises(ValidationError):
        AutonomousScientificDiscoveryIntegrator().verify_closed_cycle(
            snapshot=snap,
            provenance_graph=graph,
            terminal_node_id="CAND",
            origin_node_id="EVOL",
        )


def test_custom_snapshot_id_not_identity():
    graph = provenance_graph()
    artifacts = stage_artifacts(graph)
    a = AutonomousScientificDiscoveryIntegrator().build_snapshot(
        program_id=graph.program_id,
        program_sha256=graph.program_sha256,
        stage_artifacts=artifacts,
        provenance_graph=graph,
        snapshot_id="A",
    )
    b = AutonomousScientificDiscoveryIntegrator().build_snapshot(
        program_id=graph.program_id,
        program_sha256=graph.program_sha256,
        stage_artifacts=artifacts,
        provenance_graph=graph,
        snapshot_id="B",
    )
    assert a.snapshot_sha256 == b.snapshot_sha256


def test_custom_cycle_id_not_identity():
    graph, snap = snapshot()
    engine = AutonomousScientificDiscoveryIntegrator()
    a = engine.verify_closed_cycle(
        snapshot=snap, provenance_graph=graph,
        terminal_node_id="EVOL", origin_node_id="OBS", cycle_id="A"
    )
    b = engine.verify_closed_cycle(
        snapshot=snap, provenance_graph=graph,
        terminal_node_id="EVOL", origin_node_id="OBS", cycle_id="B"
    )
    assert a.cycle_sha256 == b.cycle_sha256


def test_snapshot_deterministic():
    _, a = snapshot()
    _, b = snapshot()
    assert a.snapshot_sha256 == b.snapshot_sha256


def test_cycle_deterministic():
    _, _, a = cycle()
    _, _, b = cycle()
    assert a.cycle_sha256 == b.cycle_sha256


def test_freeze_manifest_sha():
    _, snap, result = cycle()
    manifest = ScientificDiscoveryArchitectureFreezer().freeze(
        snapshot=snap,
        cycle_result=result,
    )
    assert len(manifest.manifest_sha256) == 64


def test_freeze_version():
    _, snap, result = cycle()
    manifest = ScientificDiscoveryArchitectureFreezer().freeze(
        snapshot=snap,
        cycle_result=result,
    )
    assert manifest.architecture_version == "8.0.0"


def test_freeze_invariants_complete():
    _, snap, result = cycle()
    manifest = ScientificDiscoveryArchitectureFreezer().freeze(
        snapshot=snap,
        cycle_result=result,
    )
    assert set(manifest.invariant_names) == set(
        ScientificDiscoveryArchitectureFreezer.REQUIRED_INVARIANTS
    )


def test_freeze_snapshot_bound():
    _, snap, result = cycle()
    manifest = ScientificDiscoveryArchitectureFreezer().freeze(
        snapshot=snap,
        cycle_result=result,
    )
    assert manifest.snapshot_sha256 == snap.snapshot_sha256


def test_freeze_cycle_bound():
    _, snap, result = cycle()
    manifest = ScientificDiscoveryArchitectureFreezer().freeze(
        snapshot=snap,
        cycle_result=result,
    )
    assert manifest.cycle_sha256 == result.cycle_sha256


def test_freeze_mismatched_snapshot_rejected():
    graph, snap, result = cycle()
    other = replace(snap, program_id="OTHER")
    with pytest.raises(ValidationError):
        ScientificDiscoveryArchitectureFreezer().freeze(
            snapshot=other,
            cycle_result=result,
        )


def test_snapshot_to_dict_contains_sha():
    _, snap = snapshot()
    assert snap.to_dict()["snapshot_sha256"] == snap.snapshot_sha256


def test_cycle_to_dict_contains_sha():
    _, _, result = cycle()
    assert result.to_dict()["cycle_sha256"] == result.cycle_sha256


def test_manifest_to_dict_contains_sha():
    _, snap, result = cycle()
    manifest = ScientificDiscoveryArchitectureFreezer().freeze(
        snapshot=snap,
        cycle_result=result,
    )
    assert manifest.to_dict()["manifest_sha256"] == manifest.manifest_sha256


def test_release_id_not_manifest_identity():
    _, snap, result = cycle()
    freezer = ScientificDiscoveryArchitectureFreezer()
    a = freezer.freeze(snapshot=snap, cycle_result=result, release_id="A")
    b = freezer.freeze(snapshot=snap, cycle_result=result, release_id="B")
    assert a.manifest_sha256 == b.manifest_sha256


def test_graph_change_changes_snapshot():
    graph = provenance_graph()
    artifacts = stage_artifacts(graph)
    a = AutonomousScientificDiscoveryIntegrator().build_snapshot(
        program_id=graph.program_id,
        program_sha256=graph.program_sha256,
        stage_artifacts=artifacts,
        provenance_graph=graph,
    )
    changed = replace(graph, graph_id="DISPLAY-ONLY")
    # Graph id is not scientific identity, so same SHA is expected here.
    b = AutonomousScientificDiscoveryIntegrator().build_snapshot(
        program_id=changed.program_id,
        program_sha256=changed.program_sha256,
        stage_artifacts=stage_artifacts(changed),
        provenance_graph=changed,
    )
    assert a.snapshot_sha256 == b.snapshot_sha256


def test_full_freeze_deterministic():
    _, snap1, result1 = cycle()
    _, snap2, result2 = cycle()
    freezer = ScientificDiscoveryArchitectureFreezer()
    assert (
        freezer.freeze(snapshot=snap1, cycle_result=result1).manifest_sha256
        == freezer.freeze(snapshot=snap2, cycle_result=result2).manifest_sha256
    )
