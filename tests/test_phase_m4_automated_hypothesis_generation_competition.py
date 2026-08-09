from dataclasses import replace

import pytest

from kernel.exceptions import ValidationError
from scientific_discovery import (
    AutomatedHypothesisGenerator,
    CandidateEvaluationPolicy,
    DiscoveryCandidateBatch,
    DiscoveryCandidateKind,
    DiscoveryScope,
    DiscoverySignal,
    DiscoverySourceRole,
    HypothesisCompetitionDecision,
    HypothesisCompetitionPolicy,
    HypothesisEvidenceLink,
    HypothesisExpectedRelation,
    HypothesisGenerationPolicy,
    HypothesisPrediction,
    ScientificArtifactRef,
    ScientificDiscoveryCandidate,
    ScientificDiscoveryCandidateEvaluator,
    ScientificHypothesis,
    ScientificHypothesisCompetitor,
    ScientificHypothesisKind,
    validate_competition_inputs,
    validate_generation_inputs,
)


def source():
    return ScientificArtifactRef(
        artifact_type="m2-discovery-batch",
        artifact_id="SOURCE-M4",
        artifact_sha256="a" * 64,
        role=DiscoverySourceRole.PRIMARY,
    )


def candidate(
    candidate_id="HIGH",
    score_level="high",
    kind=DiscoveryCandidateKind.PATTERN,
):
    levels = {
        "high": (0.95, 0.90, 0.95, 0.90),
        "mid": (0.60, 0.55, 0.65, 0.60),
        "low": (0.15, 0.20, 0.20, 0.20),
    }
    salience, novelty, reproducibility, strength = levels[score_level]

    return ScientificDiscoveryCandidate(
        candidate_id=candidate_id,
        kind=kind,
        title=f"Candidate {candidate_id}",
        statement=f"Candidate statement {candidate_id}.",
        scope=DiscoveryScope(
            domain="m4-hypothesis",
            coordinates=(("candidate", candidate_id),),
        ),
        sources=(source(),),
        signals=(
            DiscoverySignal(
                signal_id=f"SIGNAL-{candidate_id}",
                metric_id=f"metric_{candidate_id.lower()}",
                value=1.0,
                strength=strength,
            ),
        ),
        salience=salience,
        novelty=novelty,
        reproducibility=reproducibility,
    )


def batch(candidates=None):
    if candidates is None:
        candidates = (
            candidate("HIGH", "high"),
            candidate("MID", "mid"),
            candidate("LOW", "low"),
        )

    return DiscoveryCandidateBatch(
        batch_id="BATCH-M4",
        program_id="PROGRAM-M4",
        program_sha256="f" * 64,
        source_artifacts=(source(),),
        candidates=tuple(candidates),
    )


def ranking_for(b=None):
    b = batch() if b is None else b
    return ScientificDiscoveryCandidateEvaluator().evaluate(
        batch=b,
        policy=CandidateEvaluationPolicy(),
    )


def generation(policy=None, b=None):
    b = batch() if b is None else b
    ranking = ranking_for(b)
    result = AutomatedHypothesisGenerator().generate(
        batch=b,
        ranking=ranking,
        policy=policy,
    )
    return b, ranking, result


def evidence_for(
    hypothesis,
    *,
    evidence_id,
    support,
    reliability=1.0,
    digest_char="b",
):
    return HypothesisEvidenceLink(
        evidence_id=evidence_id,
        evidence_sha256=digest_char * 64,
        hypothesis_sha256=hypothesis.hypothesis_sha256,
        support=support,
        reliability=reliability,
    )


def test_prediction_sha():
    item = HypothesisPrediction(
        "PRED",
        "metric",
        "Prediction statement.",
        HypothesisExpectedRelation.REPLICATE,
        0.9,
    )
    assert len(item.prediction_sha256) == 64


def test_prediction_bad_power_rejected():
    with pytest.raises(ValidationError):
        HypothesisPrediction(
            "PRED",
            "metric",
            "Prediction statement.",
            HypothesisExpectedRelation.REPLICATE,
            1.1,
        )


def test_hypothesis_requires_prediction():
    with pytest.raises(ValidationError):
        ScientificHypothesis(
            "H",
            "a" * 64,
            ScientificHypothesisKind.STRUCTURAL,
            "Statement.",
            "Rationale.",
            (),
            0.5,
        )


def test_hypothesis_sha():
    _, _, result = generation()
    assert all(
        len(item.hypothesis_sha256) == 64
        for item in result.hypotheses
    )


def test_generation_sha():
    _, _, result = generation()
    assert len(result.generation_sha256) == 64


def test_default_generation_three_hypotheses_for_promoted_candidate():
    _, _, result = generation()
    assert len(result.hypotheses) == 3


def test_generation_contains_structural():
    _, _, result = generation()
    assert ScientificHypothesisKind.STRUCTURAL in {
        item.kind
        for item in result.hypotheses
    }


def test_generation_contains_null():
    _, _, result = generation()
    assert ScientificHypothesisKind.NULL in {
        item.kind
        for item in result.hypotheses
    }


def test_generation_contains_artifact():
    _, _, result = generation()
    assert ScientificHypothesisKind.ARTIFACT in {
        item.kind
        for item in result.hypotheses
    }


def test_only_promoted_candidate_generates():
    b, ranking, result = generation()
    promoted_hashes = {
        item.candidate_sha256
        for item in ranking.promoted_records
    }
    assert {
        item.source_candidate_sha256
        for item in result.hypotheses
    } == promoted_hashes


def test_generation_without_null():
    _, _, result = generation(
        HypothesisGenerationPolicy(
            include_null_alternative=False,
        )
    )
    assert ScientificHypothesisKind.NULL not in {
        item.kind
        for item in result.hypotheses
    }


def test_generation_without_artifact():
    _, _, result = generation(
        HypothesisGenerationPolicy(
            include_artifact_alternative=False,
        )
    )
    assert ScientificHypothesisKind.ARTIFACT not in {
        item.kind
        for item in result.hypotheses
    }


def test_no_eligible_promoted_candidate_rejected():
    b = batch(
        candidates=(
            candidate("MID", "mid"),
            candidate("LOW", "low"),
        )
    )
    ranking = ranking_for(b)
    with pytest.raises(ValidationError):
        AutomatedHypothesisGenerator().generate(
            batch=b,
            ranking=ranking,
        )


def test_generation_order_deterministic():
    b = batch()
    ranking = ranking_for(b)
    a = AutomatedHypothesisGenerator().generate(
        batch=b,
        ranking=ranking,
    )
    b_result = AutomatedHypothesisGenerator().generate(
        batch=b,
        ranking=ranking,
    )
    assert a.generation_sha256 == b_result.generation_sha256


def test_custom_generation_id_not_identity():
    b = batch()
    ranking = ranking_for(b)
    a = AutomatedHypothesisGenerator().generate(
        batch=b,
        ranking=ranking,
        generation_id="A",
    )
    z = AutomatedHypothesisGenerator().generate(
        batch=b,
        ranking=ranking,
        generation_id="Z",
    )
    assert a.generation_sha256 == z.generation_sha256


def test_generation_program_identity_bound():
    b, ranking, result = generation()
    assert result.program_id == b.program_id
    assert result.program_sha256 == b.program_sha256


def test_generation_source_batch_bound():
    b, ranking, result = generation()
    assert result.source_batch_sha256 == b.batch_sha256


def test_generation_source_ranking_bound():
    b, ranking, result = generation()
    assert result.source_ranking_sha256 == ranking.ranking_sha256


def test_generation_policy_bound():
    policy = HypothesisGenerationPolicy()
    _, _, result = generation(policy)
    assert result.policy_sha256 == policy.policy_sha256


def test_generation_input_validation():
    b = batch()
    ranking = ranking_for(b)
    validate_generation_inputs(
        batch=b,
        ranking=ranking,
    )


def test_generation_wrong_batch_rejected():
    b = batch()
    ranking = ranking_for(b)
    bad = replace(b, program_id="OTHER")
    with pytest.raises(ValidationError):
        AutomatedHypothesisGenerator().generate(
            batch=bad,
            ranking=ranking,
        )


def test_generation_bad_policy_rejected():
    b = batch()
    ranking = ranking_for(b)
    with pytest.raises(ValidationError):
        AutomatedHypothesisGenerator().generate(
            batch=b,
            ranking=ranking,
            policy="bad",
        )


def test_evidence_link_sha():
    _, _, result = generation()
    item = evidence_for(
        result.hypotheses[0],
        evidence_id="E1",
        support=0.8,
    )
    assert len(item.link_sha256) == 64


def test_evidence_support_bounds():
    _, _, result = generation()
    with pytest.raises(ValidationError):
        evidence_for(
            result.hypotheses[0],
            evidence_id="E1",
            support=1.1,
        )


def test_competition_policy_weights():
    with pytest.raises(ValidationError):
        HypothesisCompetitionPolicy(
            evidence_weight=0.8,
            prior_weight=0.8,
        )


def test_competition_sha():
    _, _, result = generation()
    links = tuple(
        evidence_for(
            h,
            evidence_id=f"E{index}",
            support=0.0,
            digest_char=chr(ord("b") + index),
        )
        for index, h in enumerate(result.hypotheses)
    )
    competition = ScientificHypothesisCompetitor().compete(
        generation=result,
        hypotheses=result.hypotheses,
        evidence_links=links,
    )
    assert len(competition.competition_sha256) == 64


def test_positive_evidence_supports_structural():
    _, _, result = generation()
    structural = next(
        h
        for h in result.hypotheses
        if h.kind is ScientificHypothesisKind.STRUCTURAL
    )
    others = tuple(
        h
        for h in result.hypotheses
        if h is not structural
    )
    links = (
        evidence_for(
            structural,
            evidence_id="E-S",
            support=1.0,
            digest_char="b",
        ),
        evidence_for(
            others[0],
            evidence_id="E-O1",
            support=-0.8,
            digest_char="c",
        ),
        evidence_for(
            others[1],
            evidence_id="E-O2",
            support=-0.8,
            digest_char="d",
        ),
    )
    competition = ScientificHypothesisCompetitor().compete(
        generation=result,
        hypotheses=result.hypotheses,
        evidence_links=links,
    )
    top = competition.records[0]
    assert top.hypothesis_sha256 == structural.hypothesis_sha256
    assert top.decision is HypothesisCompetitionDecision.SUPPORT


def test_negative_evidence_can_reject():
    _, _, result = generation()
    links = tuple(
        evidence_for(
            h,
            evidence_id=f"E{index}",
            support=-1.0,
            digest_char=chr(ord("b") + index),
        )
        for index, h in enumerate(result.hypotheses)
    )
    competition = ScientificHypothesisCompetitor().compete(
        generation=result,
        hypotheses=result.hypotheses,
        evidence_links=links,
    )
    assert all(
        item.decision in (
            HypothesisCompetitionDecision.REJECT,
            HypothesisCompetitionDecision.HOLD,
        )
        for item in competition.records
    )


def test_zero_reliability_is_neutral():
    _, _, result = generation()
    h = result.hypotheses[0]
    links = (
        evidence_for(
            h,
            evidence_id="E0",
            support=1.0,
            reliability=0.0,
        ),
    )
    # Need at least one link overall; hypotheses without links are neutral too.
    competition = ScientificHypothesisCompetitor().compete(
        generation=result,
        hypotheses=result.hypotheses,
        evidence_links=links,
    )
    record = next(
        item
        for item in competition.records
        if item.hypothesis_sha256 == h.hypothesis_sha256
    )
    assert record.evidence_score == pytest.approx(0.5)


def test_competition_ranks_contiguous():
    _, _, result = generation()
    links = tuple(
        evidence_for(
            h,
            evidence_id=f"E{index}",
            support=0.0,
            digest_char=chr(ord("b") + index),
        )
        for index, h in enumerate(result.hypotheses)
    )
    competition = ScientificHypothesisCompetitor().compete(
        generation=result,
        hypotheses=result.hypotheses,
        evidence_links=links,
    )
    assert tuple(item.rank for item in competition.records) == (1, 2, 3)


def test_competition_order_invariant():
    _, _, result = generation()
    links = tuple(
        evidence_for(
            h,
            evidence_id=f"E{index}",
            support=0.2 * index,
            digest_char=chr(ord("b") + index),
        )
        for index, h in enumerate(result.hypotheses)
    )
    a = ScientificHypothesisCompetitor().compete(
        generation=result,
        hypotheses=result.hypotheses,
        evidence_links=links,
    )
    b = ScientificHypothesisCompetitor().compete(
        generation=result,
        hypotheses=tuple(reversed(result.hypotheses)),
        evidence_links=tuple(reversed(links)),
    )
    assert a.competition_sha256 == b.competition_sha256


def test_custom_competition_id_not_identity():
    _, _, result = generation()
    links = tuple(
        evidence_for(
            h,
            evidence_id=f"E{index}",
            support=0.0,
            digest_char=chr(ord("b") + index),
        )
        for index, h in enumerate(result.hypotheses)
    )
    a = ScientificHypothesisCompetitor().compete(
        generation=result,
        hypotheses=result.hypotheses,
        evidence_links=links,
        competition_id="A",
    )
    b = ScientificHypothesisCompetitor().compete(
        generation=result,
        hypotheses=result.hypotheses,
        evidence_links=links,
        competition_id="B",
    )
    assert a.competition_sha256 == b.competition_sha256


def test_unknown_hypothesis_evidence_rejected():
    _, _, result = generation()
    bad = HypothesisEvidenceLink(
        evidence_id="BAD",
        evidence_sha256="b" * 64,
        hypothesis_sha256="e" * 64,
        support=0.0,
        reliability=1.0,
    )
    with pytest.raises(ValidationError):
        ScientificHypothesisCompetitor().compete(
            generation=result,
            hypotheses=result.hypotheses,
            evidence_links=(bad,),
        )


def test_duplicate_evidence_ids_rejected():
    _, _, result = generation()
    h1, h2 = result.hypotheses[:2]
    links = (
        evidence_for(
            h1,
            evidence_id="SAME",
            support=0.5,
            digest_char="b",
        ),
        evidence_for(
            h2,
            evidence_id="SAME",
            support=-0.5,
            digest_char="c",
        ),
    )
    with pytest.raises(ValidationError):
        ScientificHypothesisCompetitor().compete(
            generation=result,
            hypotheses=result.hypotheses,
            evidence_links=links,
        )


def test_missing_evidence_rejected():
    _, _, result = generation()
    with pytest.raises(ValidationError):
        ScientificHypothesisCompetitor().compete(
            generation=result,
            hypotheses=result.hypotheses,
            evidence_links=(),
        )


def test_bad_competition_policy_rejected():
    _, _, result = generation()
    h = result.hypotheses[0]
    link = evidence_for(
        h,
        evidence_id="E1",
        support=0.0,
    )
    with pytest.raises(ValidationError):
        ScientificHypothesisCompetitor().compete(
            generation=result,
            hypotheses=result.hypotheses,
            evidence_links=(link,),
            policy="bad",
        )


def test_competition_input_validation():
    _, _, result = generation()
    links = tuple(
        evidence_for(
            h,
            evidence_id=f"E{index}",
            support=0.0,
            digest_char=chr(ord("b") + index),
        )
        for index, h in enumerate(result.hypotheses)
    )
    validate_competition_inputs(
        generation=result,
        hypotheses=result.hypotheses,
        evidence_links=links,
    )


def test_hypothesis_input_not_mutated():
    _, _, result = generation()
    before = tuple(
        item.hypothesis_sha256
        for item in result.hypotheses
    )
    links = tuple(
        evidence_for(
            h,
            evidence_id=f"E{index}",
            support=0.0,
            digest_char=chr(ord("b") + index),
        )
        for index, h in enumerate(result.hypotheses)
    )
    ScientificHypothesisCompetitor().compete(
        generation=result,
        hypotheses=result.hypotheses,
        evidence_links=links,
    )
    after = tuple(
        item.hypothesis_sha256
        for item in result.hypotheses
    )
    assert before == after


def test_generation_to_dict_contains_sha():
    _, _, result = generation()
    assert (
        result.to_dict()["generation_sha256"]
        == result.generation_sha256
    )


def test_competition_to_dict_contains_sha():
    _, _, result = generation()
    links = tuple(
        evidence_for(
            h,
            evidence_id=f"E{index}",
            support=0.0,
            digest_char=chr(ord("b") + index),
        )
        for index, h in enumerate(result.hypotheses)
    )
    competition = ScientificHypothesisCompetitor().compete(
        generation=result,
        hypotheses=result.hypotheses,
        evidence_links=links,
    )
    assert (
        competition.to_dict()["competition_sha256"]
        == competition.competition_sha256
    )


def test_competition_policy_change_changes_identity():
    _, _, result = generation()
    links = tuple(
        evidence_for(
            h,
            evidence_id=f"E{index}",
            support=0.0,
            digest_char=chr(ord("b") + index),
        )
        for index, h in enumerate(result.hypotheses)
    )
    a = ScientificHypothesisCompetitor().compete(
        generation=result,
        hypotheses=result.hypotheses,
        evidence_links=links,
    )
    b = ScientificHypothesisCompetitor().compete(
        generation=result,
        hypotheses=result.hypotheses,
        evidence_links=links,
        policy=HypothesisCompetitionPolicy(
            evidence_weight=0.60,
            prior_weight=0.40,
            support_threshold=0.70,
            reject_threshold=0.35,
        ),
    )
    assert a.competition_sha256 != b.competition_sha256
