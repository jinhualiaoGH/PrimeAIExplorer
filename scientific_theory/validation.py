from __future__ import annotations

from kernel.exceptions import ValidationError

from .contracts import (
    ExplanatoryModel,
    PredictionKind,
    ScientificTheory,
    TheoryCandidateSet,
)


def validate_scientific_theory(
    theory: ScientificTheory,
) -> None:
    if not isinstance(theory, ScientificTheory):
        raise ValidationError(
            "theory must be ScientificTheory."
        )

    provenance_evidence = set(
        theory.provenance.discovery_artifact_sha256s
    )

    for prediction in theory.novel_predictions:
        if set(prediction.validation_evidence_sha256s) & set(
            prediction.derivation_evidence_sha256s
        ):
            raise ValidationError(
                "novel prediction validation evidence overlaps derivation evidence."
            )

    evidence_graphs = {
        link.source_provenance_graph_sha256
        for link in theory.evidence_links
    }
    if not evidence_graphs.issubset(
        set(theory.provenance.provenance_graph_sha256s)
    ):
        raise ValidationError(
            "theory evidence links reference provenance graphs not frozen in theory provenance."
        )


def validate_theory_candidate_set(
    candidate_set: TheoryCandidateSet,
) -> None:
    if not isinstance(candidate_set, TheoryCandidateSet):
        raise ValidationError(
            "candidate_set must be TheoryCandidateSet."
        )

    theories = {
        item.theory_sha256: item
        for item in candidate_set.theories
    }

    for theory in candidate_set.theories:
        validate_scientific_theory(theory)

    for model in candidate_set.models:
        if model.theory_sha256 not in theories:
            raise ValidationError(
                "explanatory model references unknown theory."
            )

        theory = theories[model.theory_sha256]
        known = set(
            theory.provenance.discovery_artifact_sha256s
        )

        if not set(
            model.explained_artifact_sha256s
        ).issubset(known):
            raise ValidationError(
                "explanatory model may only claim coverage of frozen theory provenance artifacts."
            )


def validate_n1_public_api(module) -> None:
    required = (
        "EvidenceRelation",
        "ExplanatoryModel",
        "MechanismRelation",
        "PredictionKind",
        "ScientificTheory",
        "TheoryAssumption",
        "TheoryCandidateSet",
        "TheoryEvidenceLink",
        "TheoryMechanism",
        "TheoryPrediction",
        "TheoryProvenance",
        "TheoryScope",
        "TheoryStatus",
        "validate_n1_public_api",
        "validate_scientific_theory",
        "validate_theory_candidate_set",
    )

    for name in required:
        if not hasattr(module, name):
            raise ValidationError(
                f"scientific_theory public API missing {name}."
            )

    exported = set(getattr(module, "__all__", ()))
    missing = set(required) - exported
    if missing:
        raise ValidationError(
            "scientific_theory __all__ missing: "
            + ", ".join(sorted(missing))
        )
