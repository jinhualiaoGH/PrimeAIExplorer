from kernel.exceptions import ValidationError

from .theory_competition_contracts import TheoryCompetitionResult
from .theory_formation_contracts import TheoryFormationResult


def validate_theory_competition_result(
    *,
    formation_result,
    competition_result,
):
    if not isinstance(formation_result, TheoryFormationResult):
        raise ValidationError(
            "formation_result must be TheoryFormationResult."
        )
    if not isinstance(
        competition_result,
        TheoryCompetitionResult,
    ):
        raise ValidationError(
            "competition_result must be TheoryCompetitionResult."
        )

    if (
        competition_result.formation_result_sha256
        != formation_result.result_sha256
    ):
        raise ValidationError(
            "competition result is not bound to formation result."
        )

    known = {
        candidate.theory_sha256
        for candidate in formation_result.candidates
    }
    scored = {
        score.theory_sha256
        for score in competition_result.scores
    }

    if known != scored:
        raise ValidationError(
            "competition score set does not match formed theory set."
        )

    for assessment in competition_result.consistency_assessments:
        if assessment.left_theory_sha256 not in known:
            raise ValidationError(
                "consistency assessment references unknown left theory."
            )
        if assessment.right_theory_sha256 not in known:
            raise ValidationError(
                "consistency assessment references unknown right theory."
            )


def validate_n4_public_api(module):
    required = (
        "ConsistencyState",
        "TheoryCompetitionDisposition",
        "TheoryCompetitionEngine",
        "TheoryCompetitionPolicy",
        "TheoryCompetitionResult",
        "TheoryCompetitionScore",
        "TheoryConsistencyAssessment",
        "validate_n4_public_api",
        "validate_theory_competition_result",
    )
    exported = set(getattr(module, "__all__", ()))

    for name in required:
        if not hasattr(module, name):
            raise ValidationError(
                f"scientific_theory public API missing {name}."
            )
        if name not in exported:
            raise ValidationError(
                f"scientific_theory __all__ missing {name}."
            )
