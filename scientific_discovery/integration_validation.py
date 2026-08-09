from __future__ import annotations

from kernel.exceptions import ValidationError

from .integration_contracts import ScientificDiscoveryArchitectureSnapshot
from .provenance_contracts import ScientificDiscoveryProvenanceGraph
from .provenance_validation import validate_provenance_graph


def validate_m8_architecture(
    *,
    snapshot: ScientificDiscoveryArchitectureSnapshot,
    provenance_graph: ScientificDiscoveryProvenanceGraph,
) -> None:
    if not isinstance(snapshot, ScientificDiscoveryArchitectureSnapshot):
        raise ValidationError(
            "snapshot must be ScientificDiscoveryArchitectureSnapshot."
        )
    if not isinstance(provenance_graph, ScientificDiscoveryProvenanceGraph):
        raise ValidationError(
            "provenance_graph must be ScientificDiscoveryProvenanceGraph."
        )

    validate_provenance_graph(provenance_graph)

    if snapshot.program_id != provenance_graph.program_id:
        raise ValidationError("M8 program ID mismatch.")
    if snapshot.program_sha256 != provenance_graph.program_sha256:
        raise ValidationError("M8 program SHA mismatch.")
    if snapshot.provenance_graph_sha256 != provenance_graph.graph_sha256:
        raise ValidationError("M8 provenance graph SHA mismatch.")
