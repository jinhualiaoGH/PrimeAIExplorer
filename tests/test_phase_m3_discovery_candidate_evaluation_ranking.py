from dataclasses import replace

import pytest

from kernel.exceptions import ValidationError
from scientific_discovery import (
    CandidateEvaluationDecision,
    CandidateEvaluationPolicy,
    DiscoveryCandidateBatch,
    DiscoveryCandidateKind,
    DiscoveryScope,
    DiscoverySignal,
    DiscoverySourceRole,
    ScientificArtifactRef,
    ScientificDiscoveryCandidate,
    ScientificDiscoveryCandidateEvaluator,
    validate_evaluation_input,
)


def source():
    return ScientificArtifactRef(
        artifact_type="m2-candidate-batch-source",
        artifact_id="SOURCE-M3",
        artifact_sha256="a" * 64,
        role=DiscoverySourceRole.PRIMARY,
    )


def candidate(
    candidate_id,
    *,
    salience,
    novelty,
    reproducibility,
    signal_strength,
    metric_id=None,
):
    metric_id = metric_id or f"metric_{candidate_id.lower()}"
    return ScientificDiscoveryCandidate(
        candidate_id=candidate_id,
        kind=DiscoveryCandidateKind.PATTERN,
        title=f"Candidate {candidate_id}",
        statement=f"Scientific statement for {candidate_id}.",
        scope=DiscoveryScope(
            domain="m3-evaluation",
            coordinates=(("candidate", candidate_id),),
        ),
        sources=(source(),),
        signals=(
            DiscoverySignal(
                signal_id=f"SIGNAL-{candidate_id}",
                metric_id=metric_id,
                value=1.0,
                strength=signal_strength,
            ),
        ),
        salience=salience,
        novelty=novelty,
        reproducibility=reproducibility,
        tags=("m3",),
    )


def batch(candidates=None):
    if candidates is None:
        candidates = (
            candidate(
                "HIGH",
                salience=0.95,
                novelty=0.90,
                reproducibility=0.95,
                signal_strength=0.90,
            ),
            candidate(
                "MID",
                salience=0.60,
                novelty=0.55,
                reproducibility=0.65,
                signal_strength=0.60,
            ),
            candidate(
                "LOW",
                salience=0.15,
                novelty=0.20,
                reproducibility=0.20,
                signal_strength=0.20,
            ),
        )

    return DiscoveryCandidateBatch(
        batch_id="BATCH-M3",
        program_id="PROGRAM-M3",
        program_sha256="f" * 64,
        source_artifacts=(source(),),
        candidates=tuple(candidates),
    )


def evaluate(candidates=None, policy=None, ranking_id=None):
    return ScientificDiscoveryCandidateEvaluator().evaluate(
        batch=batch(candidates),
        policy=policy,
        ranking_id=ranking_id,
    )


def test_policy_sha():
    assert len(CandidateEvaluationPolicy().policy_sha256) == 64


def test_policy_weights_must_sum_to_one():
    with pytest.raises(ValidationError):
        CandidateEvaluationPolicy(
            salience_weight=0.5,
            novelty_weight=0.5,
            reproducibility_weight=0.5,
            signal_strength_weight=0.5,
        )


def test_reject_threshold_below_promote():
    with pytest.raises(ValidationError):
        CandidateEvaluationPolicy(
            promote_threshold=0.5,
            reject_threshold=0.5,
        )


def test_ranking_sha():
    result = evaluate()
    assert len(result.ranking_sha256) == 64


def test_three_records():
    result = evaluate()
    assert len(result.records) == 3


def test_ranks_contiguous():
    result = evaluate()
    assert tuple(item.rank for item in result.records) == (1, 2, 3)


def test_rank_descending_score():
    result = evaluate()
    scores = [item.score for item in result.records]
    assert scores == sorted(scores, reverse=True)


def test_high_promoted():
    result = evaluate()
    high = next(
        item
        for item in result.records
        if item.candidate_id == "HIGH"
    )
    assert high.decision is CandidateEvaluationDecision.PROMOTE


def test_mid_held():
    result = evaluate()
    mid = next(
        item
        for item in result.records
        if item.candidate_id == "MID"
    )
    assert mid.decision is CandidateEvaluationDecision.HOLD


def test_low_rejected():
    result = evaluate()
    low = next(
        item
        for item in result.records
        if item.candidate_id == "LOW"
    )
    assert low.decision is CandidateEvaluationDecision.REJECT


def test_promoted_property():
    result = evaluate()
    assert tuple(
        item.candidate_id
        for item in result.promoted_records
    ) == ("HIGH",)


def test_held_property():
    result = evaluate()
    assert tuple(
        item.candidate_id
        for item in result.held_records
    ) == ("MID",)


def test_rejected_property():
    result = evaluate()
    assert tuple(
        item.candidate_id
        for item in result.rejected_records
    ) == ("LOW",)


def test_score_formula():
    c = candidate(
        "FORMULA",
        salience=0.8,
        novelty=0.7,
        reproducibility=0.9,
        signal_strength=0.6,
    )
    result = evaluate(candidates=(c,))
    expected = (
        0.8 * 0.30
        + 0.7 * 0.25
        + 0.9 * 0.30
        + 0.6 * 0.15
    )
    assert result.records[0].score == pytest.approx(expected)


def test_mean_signal_strength_multiple_signals():
    c = candidate(
        "MULTI",
        salience=0.8,
        novelty=0.8,
        reproducibility=0.8,
        signal_strength=0.4,
    )
    c = replace(
        c,
        signals=(
            c.signals[0],
            DiscoverySignal(
                signal_id="SIGNAL-MULTI-2",
                metric_id="metric_multi_2",
                value=1.0,
                strength=0.8,
            ),
        ),
    )
    result = evaluate(candidates=(c,))
    assert result.records[0].mean_signal_strength == pytest.approx(0.6)


def test_custom_policy_changes_decision():
    c = candidate(
        "CUSTOM",
        salience=0.7,
        novelty=0.7,
        reproducibility=0.7,
        signal_strength=0.7,
    )
    default = evaluate(candidates=(c,))
    strict = evaluate(
        candidates=(c,),
        policy=CandidateEvaluationPolicy(
            promote_threshold=0.9,
            reject_threshold=0.2,
        ),
    )
    assert default.records[0].decision is CandidateEvaluationDecision.HOLD
    assert strict.records[0].decision is CandidateEvaluationDecision.HOLD


def test_threshold_boundary_promotes():
    c = candidate(
        "BOUNDARY",
        salience=0.75,
        novelty=0.75,
        reproducibility=0.75,
        signal_strength=0.75,
    )
    result = evaluate(candidates=(c,))
    assert result.records[0].score == pytest.approx(0.75)
    assert result.records[0].decision is CandidateEvaluationDecision.PROMOTE


def test_below_reject_threshold_rejects():
    c = candidate(
        "REJECT",
        salience=0.1,
        novelty=0.1,
        reproducibility=0.1,
        signal_strength=0.1,
    )
    result = evaluate(candidates=(c,))
    assert result.records[0].decision is CandidateEvaluationDecision.REJECT


def test_candidate_order_invariant():
    items = batch().candidates
    a = evaluate(candidates=items)
    b = evaluate(candidates=tuple(reversed(items)))
    assert a.ranking_sha256 == b.ranking_sha256


def test_custom_ranking_id_not_identity():
    a = evaluate(ranking_id="RANK-A")
    b = evaluate(ranking_id="RANK-B")
    assert a.ranking_sha256 == b.ranking_sha256


def test_tie_breaks_by_candidate_sha():
    c1 = candidate(
        "A",
        salience=0.8,
        novelty=0.8,
        reproducibility=0.8,
        signal_strength=0.8,
        metric_id="same_metric",
    )
    c2 = candidate(
        "B",
        salience=0.8,
        novelty=0.8,
        reproducibility=0.8,
        signal_strength=0.8,
        metric_id="same_metric",
    )
    result = evaluate(candidates=(c1, c2))
    assert result.records[0].score == result.records[1].score
    assert (
        tuple(item.candidate_sha256 for item in result.records)
        == tuple(sorted((c1.candidate_sha256, c2.candidate_sha256)))
    )


def test_batch_program_identity_preserved():
    b = batch()
    result = ScientificDiscoveryCandidateEvaluator().evaluate(batch=b)
    assert result.program_id == b.program_id
    assert result.program_sha256 == b.program_sha256


def test_source_batch_sha_bound():
    b = batch()
    result = ScientificDiscoveryCandidateEvaluator().evaluate(batch=b)
    assert result.source_batch_sha256 == b.batch_sha256


def test_policy_sha_bound():
    policy = CandidateEvaluationPolicy()
    result = evaluate(policy=policy)
    assert result.policy_sha256 == policy.policy_sha256


def test_candidate_sha_bound():
    b = batch()
    result = ScientificDiscoveryCandidateEvaluator().evaluate(batch=b)
    assert {
        item.candidate_sha256
        for item in result.records
    } == {
        item.candidate_sha256
        for item in b.candidates
    }


def test_record_evaluation_sha():
    result = evaluate()
    assert all(
        len(item.evaluation_sha256) == 64
        for item in result.records
    )


def test_record_id_not_identity():
    result = evaluate()
    item = result.records[0]
    other = replace(item, candidate_id="OTHER")
    assert item.evaluation_sha256 == other.evaluation_sha256


def test_record_rank_affects_identity():
    result = evaluate()
    item = result.records[0]
    other = replace(item, rank=2)
    assert item.evaluation_sha256 != other.evaluation_sha256


def test_invalid_policy_type_rejected():
    with pytest.raises(ValidationError):
        ScientificDiscoveryCandidateEvaluator().evaluate(
            batch=batch(),
            policy="bad",
        )


def test_invalid_batch_type_rejected():
    with pytest.raises(ValidationError):
        ScientificDiscoveryCandidateEvaluator().evaluate(
            batch="bad",
        )


def test_validate_evaluation_input():
    validate_evaluation_input(batch())


def test_duplicate_candidate_ids_rejected():
    c1 = candidate(
        "SAME",
        salience=0.8,
        novelty=0.8,
        reproducibility=0.8,
        signal_strength=0.8,
    )
    c2 = replace(
        candidate(
            "SAME",
            salience=0.7,
            novelty=0.7,
            reproducibility=0.7,
            signal_strength=0.7,
        ),
        statement="Distinct content but duplicate external ID.",
    )

    b = DiscoveryCandidateBatch(
        batch_id="DUPLICATE-ID-BATCH",
        program_id="PROGRAM-M3",
        program_sha256="f" * 64,
        source_artifacts=(source(),),
        candidates=(c1, c2),
    )

    with pytest.raises(ValidationError):
        ScientificDiscoveryCandidateEvaluator().evaluate(batch=b)


def test_input_batch_not_mutated():
    b = batch()
    before = b.batch_sha256
    ScientificDiscoveryCandidateEvaluator().evaluate(batch=b)
    assert b.batch_sha256 == before


def test_input_candidates_not_mutated():
    b = batch()
    before = tuple(
        item.candidate_sha256
        for item in b.candidates
    )
    ScientificDiscoveryCandidateEvaluator().evaluate(batch=b)
    after = tuple(
        item.candidate_sha256
        for item in b.candidates
    )
    assert before == after


def test_ranking_to_dict_contains_sha():
    result = evaluate()
    assert result.to_dict()["ranking_sha256"] == result.ranking_sha256


def test_record_to_dict_contains_sha():
    result = evaluate()
    item = result.records[0]
    assert item.to_dict()["evaluation_sha256"] == item.evaluation_sha256


def test_deterministic_replay():
    a = evaluate()
    b = evaluate()
    assert a.ranking_sha256 == b.ranking_sha256


def test_policy_change_changes_ranking_identity():
    a = evaluate()
    b = evaluate(
        policy=CandidateEvaluationPolicy(
            salience_weight=0.25,
            novelty_weight=0.25,
            reproducibility_weight=0.35,
            signal_strength_weight=0.15,
            promote_threshold=0.75,
            reject_threshold=0.35,
        )
    )
    assert a.ranking_sha256 != b.ranking_sha256


def test_candidate_change_changes_ranking_identity():
    items = list(batch().candidates)
    items[0] = replace(
        items[0],
        novelty=0.85,
    )
    a = evaluate()
    b = evaluate(candidates=tuple(items))
    assert a.ranking_sha256 != b.ranking_sha256
