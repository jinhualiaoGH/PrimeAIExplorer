from kernel.exceptions import ValidationError
from .contracts import ScientificTheory
from .synthesis_contracts import CrossDiscoveryKnowledgeSynthesis
from .theory_formation_contracts import TheoryFormationResult

def validate_theory_formation_result(*, synthesis, result, theories):
    if not isinstance(synthesis, CrossDiscoveryKnowledgeSynthesis):
        raise ValidationError("synthesis must be CrossDiscoveryKnowledgeSynthesis.")
    if not isinstance(result, TheoryFormationResult):
        raise ValidationError("result must be TheoryFormationResult.")
    if result.synthesis_sha256 != synthesis.synthesis_sha256:
        raise ValidationError("theory formation result is not bound to supplied synthesis.")

    discoveries = {x.discovery_sha256 for x in synthesis.discoveries}
    clusters = {x.cluster_sha256 for x in synthesis.clusters}
    relationships = {x.relationship_sha256 for x in synthesis.relationships}
    theory_hashes = {x.theory_sha256 for x in theories if isinstance(x, ScientificTheory)}

    for candidate in result.candidates:
        if candidate.theory_sha256 not in theory_hashes:
            raise ValidationError("formed candidate references unknown scientific theory.")
        trace = candidate.trace
        if trace.synthesis_sha256 != synthesis.synthesis_sha256:
            raise ValidationError("candidate trace is not bound to synthesis.")
        if not set(trace.source_discovery_sha256s).issubset(discoveries):
            raise ValidationError("candidate trace references unknown discoveries.")
        if not set(trace.source_cluster_sha256s).issubset(clusters):
            raise ValidationError("candidate trace references unknown clusters.")
        if not set(trace.source_relationship_sha256s).issubset(relationships):
            raise ValidationError("candidate trace references unknown relationships.")

def validate_n3_public_api(module):
    required = (
        "ExplanatoryClaim", "ExplanatoryClaimKind", "FormationStrategy",
        "FormedTheoryCandidate", "TheoryFormationEngine", "TheoryFormationPolicy",
        "TheoryFormationResult", "TheoryFormationTrace",
        "validate_n3_public_api", "validate_theory_formation_result",
    )
    exported = set(getattr(module, "__all__", ()))
    for name in required:
        if not hasattr(module, name):
            raise ValidationError(f"scientific_theory public API missing {name}.")
        if name not in exported:
            raise ValidationError(f"scientific_theory __all__ missing {name}.")
