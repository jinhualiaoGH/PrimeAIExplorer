import pytest

from kernel.exceptions import ValidationError

from scientific_theory import (
    TheoryRefinementDisposition,
    TheoryRefinementEngine,
    TheoryRefinementPolicy,
    TheoryRefinementReason,
    TheoryRefinementResult,
    TheoryRefinementTarget,
    TheoryRevisionCandidate,
    validate_theory_refinement_result,
)


PARENT = "THEORY-N5-PARENT"


def target(
    target_id="TARGET-1",
    reason=TheoryRefinementReason.EXPLANATORY_POWER,
    severity=0.7,
):
    return TheoryRefinementTarget(
        target_id=target_id,
        theory_id=PARENT,
        reason=reason,
        description="Controlled refinement target.",
        severity=severity,
    )


def revision(
    revision_id="REVISION-1",
    target_ids=("TARGET-1",),
    explanatory=0.90,
    consistency=0.90,
    falsifiability=0.90,
    complexity=0.20,
    parent=PARENT,
):
    return TheoryRevisionCandidate(
        revision_id=revision_id,
        parent_theory_id=parent,
        target_ids=target_ids,
        description="Controlled theory revision.",
        explanatory_score=explanatory,
        consistency_score=consistency,
        falsifiability_score=falsifiability,
        complexity_score=complexity,
    )


def refine(
    revisions=None,
    targets=None,
    policy=None,
):
    return TheoryRefinementEngine().refine(
        parent_theory_id=PARENT,
        baseline_explanatory_score=0.70,
        baseline_consistency_score=0.80,
        baseline_falsifiability_score=0.80,
        baseline_complexity_score=0.20,
        targets=tuple(targets or (target(),)),
        revisions=tuple(revisions or (revision(),)),
        policy=policy,
    )


def test_default_revision_is_improved():
    result = refine()

    assert len(result.evolution_records) == 1
    assert (
        result.evolution_records[0].disposition
        is TheoryRefinementDisposition.IMPROVED
    )
    assert result.recommended_revision_id == "REVISION-1"


def test_result_validates():
    result = refine()
    validate_theory_refinement_result(result)


def test_deterministic_evolution_identifier():
    left = refine()
    right = refine()

    assert (
        left.evolution_records[0].evolution_id
        == right.evolution_records[0].evolution_id
    )


def test_deterministic_scientific_scores():
    left = refine()
    right = refine()

    assert (
        left.evolution_records[0].baseline_score
        == right.evolution_records[0].baseline_score
    )

    assert (
        left.evolution_records[0].revised_score
        == right.evolution_records[0].revised_score
    )


def test_parent_theory_is_preserved():
    result = refine()

    assert result.parent_theory_id == PARENT

    for candidate in result.revisions:
        assert candidate.parent_theory_id == PARENT

    for record in result.evolution_records:
        assert record.parent_theory_id == PARENT


def test_consistency_regression_blocks_improvement():
    candidate = revision(
        explanatory=1.0,
        consistency=0.79,
        falsifiability=1.0,
        complexity=0.0,
    )

    result = refine(revisions=(candidate,))
    record = result.evolution_records[0]

    assert record.revised_score > record.baseline_score
    assert (
        record.disposition
        is TheoryRefinementDisposition.DEGRADED
    )
    assert result.recommended_revision_id is None
    assert "revision reduces consistency" in record.reasons


def test_falsifiability_regression_blocks_improvement():
    candidate = revision(
        explanatory=1.0,
        consistency=1.0,
        falsifiability=0.79,
        complexity=0.0,
    )

    result = refine(revisions=(candidate,))
    record = result.evolution_records[0]

    assert record.revised_score > record.baseline_score
    assert (
        record.disposition
        is TheoryRefinementDisposition.DEGRADED
    )
    assert result.recommended_revision_id is None
    assert "revision reduces falsifiability" in record.reasons


def test_consistency_guard_can_be_disabled_explicitly():
    candidate = revision(
        explanatory=1.0,
        consistency=0.79,
        falsifiability=1.0,
        complexity=0.0,
    )

    result = refine(
        revisions=(candidate,),
        policy=TheoryRefinementPolicy(
            preserve_consistency=False,
        ),
    )

    assert (
        result.evolution_records[0].disposition
        is TheoryRefinementDisposition.IMPROVED
    )


def test_falsifiability_guard_can_be_disabled_explicitly():
    candidate = revision(
        explanatory=1.0,
        consistency=1.0,
        falsifiability=0.79,
        complexity=0.0,
    )

    result = refine(
        revisions=(candidate,),
        policy=TheoryRefinementPolicy(
            preserve_falsifiability=False,
        ),
    )

    assert (
        result.evolution_records[0].disposition
        is TheoryRefinementDisposition.IMPROVED
    )


def test_small_positive_change_is_neutral():
    candidate = revision(
        explanatory=0.72,
        consistency=0.81,
        falsifiability=0.81,
        complexity=0.20,
    )

    result = refine(revisions=(candidate,))

    assert (
        result.evolution_records[0].disposition
        is TheoryRefinementDisposition.NEUTRAL
    )
    assert result.recommended_revision_id is None


def test_negative_change_is_degraded():
    candidate = revision(
        explanatory=0.60,
        consistency=0.80,
        falsifiability=0.80,
        complexity=0.30,
    )

    result = refine(revisions=(candidate,))

    assert (
        result.evolution_records[0].disposition
        is TheoryRefinementDisposition.DEGRADED
    )


def test_best_improved_revision_is_recommended():
    weaker = revision(
        revision_id="REVISION-A",
        explanatory=0.85,
        consistency=0.86,
        falsifiability=0.86,
    )

    stronger = revision(
        revision_id="REVISION-B",
        explanatory=0.95,
        consistency=0.95,
        falsifiability=0.95,
    )

    result = refine(
        revisions=(weaker, stronger),
    )

    assert result.recommended_revision_id == "REVISION-B"


def test_degraded_revision_cannot_be_recommended():
    safe = revision(
        revision_id="REVISION-SAFE",
        explanatory=0.90,
        consistency=0.90,
        falsifiability=0.90,
    )

    unsafe = revision(
        revision_id="REVISION-UNSAFE",
        explanatory=1.0,
        consistency=0.79,
        falsifiability=1.0,
        complexity=0.0,
    )

    result = refine(
        revisions=(safe, unsafe),
    )

    assert result.recommended_revision_id == "REVISION-SAFE"


def test_complexity_penalty_affects_score():
    simple = revision(
        revision_id="REVISION-SIMPLE",
        complexity=0.10,
    )

    complex_revision = revision(
        revision_id="REVISION-COMPLEX",
        complexity=0.90,
    )

    result = refine(
        revisions=(simple, complex_revision),
    )

    scores = {
        record.revision_id: record.revised_score
        for record in result.evolution_records
    }

    assert (
        scores["REVISION-SIMPLE"]
        > scores["REVISION-COMPLEX"]
    )


def test_unknown_target_is_rejected():
    candidate = revision(
        target_ids=("UNKNOWN-TARGET",),
    )

    with pytest.raises(
        ValueError,
        match="unknown refinement target",
    ):
        refine(revisions=(candidate,))


def test_wrong_parent_is_rejected():
    candidate = revision(
        parent="OTHER-THEORY",
    )

    with pytest.raises(
        ValueError,
        match="different parent theory",
    ):
        refine(revisions=(candidate,))


@pytest.mark.parametrize(
    "minimum",
    [-0.01, 1.01],
)
def test_invalid_minimum_improvement_rejected(minimum):
    with pytest.raises(ValueError):
        TheoryRefinementPolicy(
            minimum_improvement=minimum,
        )


@pytest.mark.parametrize(
    "penalty",
    [-0.01, 1.01],
)
def test_invalid_complexity_penalty_rejected(penalty):
    with pytest.raises(ValueError):
        TheoryRefinementPolicy(
            complexity_penalty=penalty,
        )


@pytest.mark.parametrize(
    "severity",
    [-0.01, 1.01],
)
def test_invalid_target_severity_rejected(severity):
    with pytest.raises(ValueError):
        target(severity=severity)


def test_validator_rejects_non_result():
    with pytest.raises(
        ValidationError,
        match="TheoryRefinementResult",
    ):
        validate_theory_refinement_result(object())


def test_validator_rejects_unknown_recommendation():
    valid = refine()

    malformed = TheoryRefinementResult(
        parent_theory_id=valid.parent_theory_id,
        targets=valid.targets,
        revisions=valid.revisions,
        evolution_records=valid.evolution_records,
        recommended_revision_id="UNKNOWN",
    )

    with pytest.raises(
        ValidationError,
        match="recommended revision is unknown",
    ):
        validate_theory_refinement_result(malformed)


def test_no_revision_is_promoted_to_established_truth():
    result = refine()

    forbidden_attributes = (
        "established_truth",
        "truth",
        "proven",
        "confirmed_theory",
        "accepted_as_truth",
    )

    for name in forbidden_attributes:
        assert not hasattr(result, name)

    for candidate in result.revisions:
        for name in forbidden_attributes:
            assert not hasattr(candidate, name)

    for record in result.evolution_records:
        for name in forbidden_attributes:
            assert not hasattr(record, name)

@pytest.mark.parametrize(
    "value",
    (
        -0.01,
        1.01,
        float("nan"),
        float("inf"),
    ),
)
def test_evolution_record_rejects_invalid_baseline_score(value):
    from scientific_theory import TheoryEvolutionRecord

    with pytest.raises(ValueError):
        TheoryEvolutionRecord(
            evolution_id="EVOLUTION-BOUNDARY",
            parent_theory_id=PARENT,
            revision_id="REVISION-BOUNDARY",
            disposition=TheoryRefinementDisposition.IMPROVED,
            baseline_score=value,
            revised_score=0.80,
            improvement=0.10,
            reasons=("boundary test",),
        )


@pytest.mark.parametrize(
    "value",
    (
        -0.01,
        1.01,
        float("nan"),
        float("inf"),
    ),
)
def test_evolution_record_rejects_invalid_revised_score(value):
    from scientific_theory import TheoryEvolutionRecord

    with pytest.raises(ValueError):
        TheoryEvolutionRecord(
            evolution_id="EVOLUTION-BOUNDARY",
            parent_theory_id=PARENT,
            revision_id="REVISION-BOUNDARY",
            disposition=TheoryRefinementDisposition.IMPROVED,
            baseline_score=0.70,
            revised_score=value,
            improvement=0.10,
            reasons=("boundary test",),
        )


def test_evolution_record_rejects_inconsistent_improvement():
    from scientific_theory import TheoryEvolutionRecord

    with pytest.raises(
        ValueError,
        match="revised_score - baseline_score",
    ):
        TheoryEvolutionRecord(
            evolution_id="EVOLUTION-BOUNDARY",
            parent_theory_id=PARENT,
            revision_id="REVISION-BOUNDARY",
            disposition=TheoryRefinementDisposition.IMPROVED,
            baseline_score=0.70,
            revised_score=0.80,
            improvement=0.50,
            reasons=("boundary test",),
        )


def test_evolution_record_allows_valid_negative_improvement():
    from scientific_theory import TheoryEvolutionRecord

    record = TheoryEvolutionRecord(
        evolution_id="EVOLUTION-DEGRADED",
        parent_theory_id=PARENT,
        revision_id="REVISION-DEGRADED",
        disposition=TheoryRefinementDisposition.DEGRADED,
        baseline_score=0.80,
        revised_score=0.60,
        improvement=-0.20,
        reasons=("revision reduces scientific score",),
    )

    assert record.baseline_score == 0.80
    assert record.revised_score == 0.60
    assert record.improvement == pytest.approx(-0.20)


def test_evolution_record_rejects_invalid_disposition():
    from scientific_theory import TheoryEvolutionRecord

    with pytest.raises(
        ValueError,
        match="TheoryRefinementDisposition",
    ):
        TheoryEvolutionRecord(
            evolution_id="EVOLUTION-BOUNDARY",
            parent_theory_id=PARENT,
            revision_id="REVISION-BOUNDARY",
            disposition="improved",
            baseline_score=0.70,
            revised_score=0.80,
            improvement=0.10,
            reasons=("boundary test",),
        )


def test_engine_rejects_duplicate_target_ids():
    duplicate_a = target(
        target_id="TARGET-DUPLICATE",
    )
    duplicate_b = target(
        target_id="TARGET-DUPLICATE",
        reason=TheoryRefinementReason.CONSISTENCY,
    )

    with pytest.raises(
        ValueError,
        match="duplicate refinement target id",
    ):
        refine(
            targets=(
                duplicate_a,
                duplicate_b,
            ),
        )


def test_engine_rejects_duplicate_revision_ids():
    duplicate_a = revision(
        revision_id="REVISION-DUPLICATE",
        explanatory=0.90,
    )
    duplicate_b = revision(
        revision_id="REVISION-DUPLICATE",
        explanatory=0.95,
    )

    with pytest.raises(
        ValueError,
        match="duplicate revision id",
    ):
        refine(
            revisions=(
                duplicate_a,
                duplicate_b,
            ),
        )
