"""Validation for Phase N5 theory refinement."""

from __future__ import annotations

from kernel.exceptions import ValidationError

from .theory_refinement_contracts import (
    TheoryRefinementDisposition,
    TheoryRefinementResult,
)


def validate_theory_refinement_result(
    result: TheoryRefinementResult,
) -> None:

    if not isinstance(
        result,
        TheoryRefinementResult,
    ):
        raise ValidationError(
            "result must be TheoryRefinementResult."
        )

    target_ids = {
        target.target_id
        for target in result.targets
    }

    revision_ids = {
        revision.revision_id
        for revision in result.revisions
    }

    if len(target_ids) != len(result.targets):
        raise ValidationError(
            "duplicate refinement target id."
        )

    if len(revision_ids) != len(result.revisions):
        raise ValidationError(
            "duplicate revision id."
        )

    for revision in result.revisions:

        if revision.parent_theory_id != result.parent_theory_id:
            raise ValidationError(
                "revision parent does not match result parent."
            )

        if not set(revision.target_ids).issubset(target_ids):
            raise ValidationError(
                "revision references unknown target."
            )

    record_revision_ids = set()

    for record in result.evolution_records:

        if record.parent_theory_id != result.parent_theory_id:
            raise ValidationError(
                "evolution record parent mismatch."
            )

        if record.revision_id not in revision_ids:
            raise ValidationError(
                "evolution record references unknown revision."
            )

        if record.revision_id in record_revision_ids:
            raise ValidationError(
                "multiple evolution records for one revision."
            )

        record_revision_ids.add(record.revision_id)

    if record_revision_ids != revision_ids:
        raise ValidationError(
            "every revision must have exactly one evolution record."
        )

    if result.recommended_revision_id is not None:

        if result.recommended_revision_id not in revision_ids:
            raise ValidationError(
                "recommended revision is unknown."
            )

        matching = [
            record
            for record in result.evolution_records
            if record.revision_id
            == result.recommended_revision_id
        ]

        if (
            len(matching) != 1
            or matching[0].disposition
            is not TheoryRefinementDisposition.IMPROVED
        ):
            raise ValidationError(
                "recommended revision must be an improved revision."
            )
