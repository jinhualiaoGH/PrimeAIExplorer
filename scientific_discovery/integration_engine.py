from __future__ import annotations

from kernel.exceptions import ValidationError
from scientific_campaign.identity import sha256_json

from .integration_contracts import (
    AutonomousDiscoveryCycleResult,
    ScientificDiscoveryArchitectureSnapshot,
    ScientificDiscoveryStage,
    ScientificDiscoveryStageRef,
)
from .integration_validation import validate_m8_architecture
from .provenance_contracts import ScientificDiscoveryProvenanceGraph
from .provenance_graph import ScientificDiscoveryProvenanceQueryEngine


class AutonomousScientificDiscoveryIntegrator:
    def build_snapshot(
        self,
        *,
        program_id: str,
        program_sha256: str,
        stage_artifacts: dict[ScientificDiscoveryStage, tuple[str, str]],
        provenance_graph: ScientificDiscoveryProvenanceGraph,
        snapshot_id: str | None = None,
    ) -> ScientificDiscoveryArchitectureSnapshot:
        if set(stage_artifacts) != set(ScientificDiscoveryStage):
            raise ValidationError(
                "stage_artifacts must contain exactly M1-M7 stage entries."
            )

        refs = tuple(
            ScientificDiscoveryStageRef(
                stage=stage,
                artifact_sha256=stage_artifacts[stage][0],
                artifact_id=stage_artifacts[stage][1],
            )
            for stage in ScientificDiscoveryStage
        )

        resolved_id = (
            snapshot_id.strip()
            if isinstance(snapshot_id, str) and snapshot_id.strip()
            else "M8-SNAPSHOT-" + sha256_json(
                {
                    "program_id": program_id,
                    "program_sha256": program_sha256.lower(),
                    "stage_ref_sha256s": sorted(
                        x.stage_ref_sha256 for x in refs
                    ),
                    "provenance_graph_sha256": provenance_graph.graph_sha256,
                }
            )[:20].upper()
        )

        snapshot = ScientificDiscoveryArchitectureSnapshot(
            snapshot_id=resolved_id,
            program_id=program_id,
            program_sha256=program_sha256,
            stage_refs=refs,
            provenance_graph_sha256=provenance_graph.graph_sha256,
        )

        validate_m8_architecture(
            snapshot=snapshot,
            provenance_graph=provenance_graph,
        )
        return snapshot

    def verify_closed_cycle(
        self,
        *,
        snapshot: ScientificDiscoveryArchitectureSnapshot,
        provenance_graph: ScientificDiscoveryProvenanceGraph,
        terminal_node_id: str,
        origin_node_id: str,
        cycle_id: str | None = None,
    ) -> AutonomousDiscoveryCycleResult:
        validate_m8_architecture(
            snapshot=snapshot,
            provenance_graph=provenance_graph,
        )

        node_by_id = {x.node_id: x for x in provenance_graph.nodes}
        if terminal_node_id not in node_by_id:
            raise ValidationError("terminal_node_id is unknown.")
        if origin_node_id not in node_by_id:
            raise ValidationError("origin_node_id is unknown.")

        query = ScientificDiscoveryProvenanceQueryEngine().ancestors(
            provenance_graph,
            terminal_node_id,
        )
        complete = origin_node_id in set(query.node_ids)

        if not complete:
            raise ValidationError(
                "autonomous discovery cycle is not provenance-complete."
            )

        terminal = node_by_id[terminal_node_id]

        resolved_cycle_id = (
            cycle_id.strip()
            if isinstance(cycle_id, str) and cycle_id.strip()
            else "M8-CYCLE-" + sha256_json(
                {
                    "snapshot_sha256": snapshot.snapshot_sha256,
                    "terminal_artifact_sha256": terminal.artifact_sha256,
                    "lineage_query_sha256": query.query_sha256,
                }
            )[:20].upper()
        )

        return AutonomousDiscoveryCycleResult(
            cycle_id=resolved_cycle_id,
            snapshot_sha256=snapshot.snapshot_sha256,
            complete=True,
            terminal_artifact_sha256=terminal.artifact_sha256,
            lineage_query_sha256=query.query_sha256,
        )
