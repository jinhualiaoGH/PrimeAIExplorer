from dataclasses import replace

import pytest

from kernel.exceptions import ValidationError
from scientific_discovery import (
    AutomatedExperimentDesigner,
    AutomatedHypothesisGenerator,
    CandidateEvaluationPolicy,
    DiscoveryCandidateBatch,
    DiscoveryCandidateKind,
    DiscoveryScope,
    DiscoverySignal,
    DiscoverySourceRole,
    ExperimentDesignDecision,
    ExperimentDesignEvaluator,
    ExperimentDesignPolicy,
    ExperimentalFactor,
    ExperimentalFactorRole,
    HypothesisCompetitionPolicy,
    HypothesisEvidenceLink,
    ScientificArtifactRef,
    ScientificDiscoveryCandidate,
    ScientificDiscoveryCandidateEvaluator,
    ScientificHypothesisCompetitor,
    ScientificHypothesisKind,
    validate_experiment_design_inputs,
)


def source():
    return ScientificArtifactRef(
        artifact_type="m2-discovery-batch",
        artifact_id="SOURCE-M5",
        artifact_sha256="a" * 64,
        role=DiscoverySourceRole.PRIMARY,
    )


def candidate():
    return ScientificDiscoveryCandidate(
        candidate_id="CANDIDATE-M5",
        kind=DiscoveryCandidateKind.PATTERN,
        title="M5 candidate",
        statement="Candidate for experiment design.",
        scope=DiscoveryScope(
            domain="m5-design",
            coordinates=(("mode", "test"),),
        ),
        sources=(source(),),
        signals=(
            DiscoverySignal(
                signal_id="SIGNAL-M5",
                metric_id="gap_js_divergence",
                value=0.25,
                strength=0.95,
            ),
        ),
        salience=0.95,
        novelty=0.90,
        reproducibility=0.95,
    )


def stack():
    b = DiscoveryCandidateBatch(
        batch_id="BATCH-M5",
        program_id="PROGRAM-M5",
        program_sha256="f" * 64,
        source_artifacts=(source(),),
        candidates=(candidate(),),
    )

    ranking = ScientificDiscoveryCandidateEvaluator().evaluate(
        batch=b,
        policy=CandidateEvaluationPolicy(),
    )

    generation = AutomatedHypothesisGenerator().generate(
        batch=b,
        ranking=ranking,
    )

    structural = next(
        item for item in generation.hypotheses
        if item.kind is ScientificHypothesisKind.STRUCTURAL
    )
    null = next(
        item for item in generation.hypotheses
        if item.kind is ScientificHypothesisKind.NULL
    )
    artifact = next(
        item for item in generation.hypotheses
        if item.kind is ScientificHypothesisKind.ARTIFACT
    )

    evidence = (
        HypothesisEvidenceLink(
            "E-S",
            "b" * 64,
            structural.hypothesis_sha256,
            1.0,
            0.95,
        ),
        HypothesisEvidenceLink(
            "E-N",
            "c" * 64,
            null.hypothesis_sha256,
            -0.8,
            0.90,
        ),
        HypothesisEvidenceLink(
            "E-A",
            "d" * 64,
            artifact.hypothesis_sha256,
            -0.7,
            0.90,
        ),
    )

    competition = ScientificHypothesisCompetitor().compete(
        generation=generation,
        hypotheses=generation.hypotheses,
        evidence_links=evidence,
        policy=HypothesisCompetitionPolicy(),
    )

    return b, ranking, generation, competition


def designs(policy=None):
    _, _, generation, competition = stack()
    result = AutomatedExperimentDesigner().design(
        generation=generation,
        competition=competition,
        policy=policy,
    )
    return generation, competition, result


def test_factor_requires_two_levels():
    with pytest.raises(ValidationError):
        ExperimentalFactor(
            "F",
            "factor",
            ExperimentalFactorRole.INDEPENDENT,
            ("only",),
        )


def test_designs_created():
    generation, competition, result = designs()
    assert len(result) >= 1


def test_design_sha():
    generation, competition, result = designs()
    assert all(len(item.design_sha256) == 64 for item in result)


def test_design_has_controls():
    generation, competition, result = designs()
    assert all(item.controls for item in result)


def test_design_has_measurements():
    generation, competition, result = designs()
    assert all(item.measurements for item in result)


def test_design_has_discrimination_target():
    generation, competition, result = designs()
    assert all(item.discrimination_targets for item in result)


def test_design_replication_at_least_two():
    generation, competition, result = designs()
    assert all(item.replication_count >= 2 for item in result)


def test_default_replication_three():
    generation, competition, result = designs()
    assert all(item.replication_count == 3 for item in result)


def test_custom_replication_policy():
    generation, competition, result = designs(
        ExperimentDesignPolicy(
            default_replication_count=4,
        )
    )
    assert all(item.replication_count == 4 for item in result)


def test_design_generation_sha_bound():
    generation, competition, result = designs()
    assert all(
        item.generation_sha256 == generation.generation_sha256
        for item in result
    )


def test_design_competition_sha_bound():
    generation, competition, result = designs()
    assert all(
        item.competition_sha256 == competition.competition_sha256
        for item in result
    )


def test_information_gain_bounded():
    generation, competition, result = designs()
    assert all(
        0.0 <= item.expected_information_gain <= 1.0
        for item in result
    )


def test_high_discrimination_policy_can_reject_all():
    with pytest.raises(ValidationError):
        designs(
            ExperimentDesignPolicy(
                minimum_discrimination_strength=0.99,
            )
        )


def test_bad_design_policy_rejected():
    _, _, generation, competition = stack()
    with pytest.raises(ValidationError):
        AutomatedExperimentDesigner().design(
            generation=generation,
            competition=competition,
            policy="bad",
        )


def test_validate_design_inputs():
    _, _, generation, competition = stack()
    validate_experiment_design_inputs(
        generation=generation,
        competition=competition,
    )


def test_wrong_generation_rejected():
    _, _, generation, competition = stack()
    bad = replace(
        generation,
        program_id="OTHER",
    )
    with pytest.raises(ValidationError):
        AutomatedExperimentDesigner().design(
            generation=bad,
            competition=competition,
        )


def test_design_order_deterministic():
    g1, c1, d1 = designs()
    g2, c2, d2 = designs()
    assert tuple(item.design_sha256 for item in d1) == tuple(
        item.design_sha256 for item in d2
    )


def test_design_nonmutation_of_generation():
    _, _, generation, competition = stack()
    before = generation.generation_sha256
    AutomatedExperimentDesigner().design(
        generation=generation,
        competition=competition,
    )
    assert generation.generation_sha256 == before


def test_design_nonmutation_of_competition():
    _, _, generation, competition = stack()
    before = competition.competition_sha256
    AutomatedExperimentDesigner().design(
        generation=generation,
        competition=competition,
    )
    assert competition.competition_sha256 == before


def test_resource_estimate_positive():
    generation, competition, result = designs()
    assert all(
        item.resource_estimate.run_count > 0
        for item in result
    )


def test_randomization_default_true():
    generation, competition, result = designs()
    assert all(item.randomization_required for item in result)


def test_randomization_can_be_disabled():
    generation, competition, result = designs(
        ExperimentDesignPolicy(
            randomization_required=False,
        )
    )
    assert all(not item.randomization_required for item in result)


def test_evaluator_result_sha():
    generation, competition, result = designs()
    evaluated = ExperimentDesignEvaluator().evaluate(
        generation=generation,
        competition=competition,
        designs=result,
    )
    assert len(evaluated.result_sha256) == 64


def test_evaluator_design_count():
    generation, competition, result = designs()
    evaluated = ExperimentDesignEvaluator().evaluate(
        generation=generation,
        competition=competition,
        designs=result,
    )
    assert len(evaluated.designs) == len(result)


def test_evaluator_rank_contiguous():
    generation, competition, result = designs()
    evaluated = ExperimentDesignEvaluator().evaluate(
        generation=generation,
        competition=competition,
        designs=result,
    )
    assert tuple(
        item.rank for item in evaluated.evaluations
    ) == tuple(range(1, len(result) + 1))


def test_selected_design_exists_default_policy():
    generation, competition, result = designs()
    evaluated = ExperimentDesignEvaluator().evaluate(
        generation=generation,
        competition=competition,
        designs=result,
    )
    assert len(evaluated.selected_evaluations) >= 1


def test_budget_can_hold_design():
    generation, competition, result = designs()
    evaluated = ExperimentDesignEvaluator().evaluate(
        generation=generation,
        competition=competition,
        designs=result,
        policy=ExperimentDesignPolicy(
            max_run_count=1,
            max_cost_units=1.0,
            max_wall_time_units=1.0,
        ),
    )
    assert all(
        item.decision is ExperimentDesignDecision.HOLD
        for item in evaluated.evaluations
    )


def test_evaluation_generation_sha_bound():
    generation, competition, result = designs()
    evaluated = ExperimentDesignEvaluator().evaluate(
        generation=generation,
        competition=competition,
        designs=result,
    )
    assert evaluated.generation_sha256 == generation.generation_sha256


def test_evaluation_competition_sha_bound():
    generation, competition, result = designs()
    evaluated = ExperimentDesignEvaluator().evaluate(
        generation=generation,
        competition=competition,
        designs=result,
    )
    assert evaluated.competition_sha256 == competition.competition_sha256


def test_evaluation_policy_sha_bound():
    generation, competition, result = designs()
    policy = ExperimentDesignPolicy()
    evaluated = ExperimentDesignEvaluator().evaluate(
        generation=generation,
        competition=competition,
        designs=result,
        policy=policy,
    )
    assert evaluated.policy_sha256 == policy.policy_sha256


def test_custom_result_id_not_identity():
    generation, competition, result = designs()
    a = ExperimentDesignEvaluator().evaluate(
        generation=generation,
        competition=competition,
        designs=result,
        result_id="A",
    )
    b = ExperimentDesignEvaluator().evaluate(
        generation=generation,
        competition=competition,
        designs=result,
        result_id="B",
    )
    assert a.result_sha256 == b.result_sha256


def test_design_input_order_invariant():
    generation, competition, result = designs()
    a = ExperimentDesignEvaluator().evaluate(
        generation=generation,
        competition=competition,
        designs=result,
    )
    b = ExperimentDesignEvaluator().evaluate(
        generation=generation,
        competition=competition,
        designs=tuple(reversed(result)),
    )
    assert a.result_sha256 == b.result_sha256


def test_bad_evaluation_policy_rejected():
    generation, competition, result = designs()
    with pytest.raises(ValidationError):
        ExperimentDesignEvaluator().evaluate(
            generation=generation,
            competition=competition,
            designs=result,
            policy="bad",
        )


def test_empty_designs_rejected():
    _, _, generation, competition = stack()
    with pytest.raises(ValidationError):
        ExperimentDesignEvaluator().evaluate(
            generation=generation,
            competition=competition,
            designs=(),
        )


def test_wrong_design_generation_rejected():
    generation, competition, result = designs()
    bad = replace(
        result[0],
        generation_sha256="e" * 64,
    )
    with pytest.raises(ValidationError):
        ExperimentDesignEvaluator().evaluate(
            generation=generation,
            competition=competition,
            designs=(bad,),
        )


def test_wrong_design_competition_rejected():
    generation, competition, result = designs()
    bad = replace(
        result[0],
        competition_sha256="e" * 64,
    )
    with pytest.raises(ValidationError):
        ExperimentDesignEvaluator().evaluate(
            generation=generation,
            competition=competition,
            designs=(bad,),
        )


def test_result_to_dict_contains_sha():
    generation, competition, result = designs()
    evaluated = ExperimentDesignEvaluator().evaluate(
        generation=generation,
        competition=competition,
        designs=result,
    )
    assert (
        evaluated.to_dict()["result_sha256"]
        == evaluated.result_sha256
    )


def test_design_to_dict_contains_sha():
    generation, competition, result = designs()
    assert (
        result[0].to_dict()["design_sha256"]
        == result[0].design_sha256
    )


def test_policy_change_changes_result_identity():
    generation, competition, result = designs()
    a = ExperimentDesignEvaluator().evaluate(
        generation=generation,
        competition=competition,
        designs=result,
    )
    b = ExperimentDesignEvaluator().evaluate(
        generation=generation,
        competition=competition,
        designs=result,
        policy=ExperimentDesignPolicy(
            minimum_information_gain=0.40,
        ),
    )
    assert a.result_sha256 != b.result_sha256


def test_deterministic_replay():
    generation, competition, result = designs()
    a = ExperimentDesignEvaluator().evaluate(
        generation=generation,
        competition=competition,
        designs=result,
    )
    b = ExperimentDesignEvaluator().evaluate(
        generation=generation,
        competition=competition,
        designs=result,
    )
    assert a.result_sha256 == b.result_sha256
