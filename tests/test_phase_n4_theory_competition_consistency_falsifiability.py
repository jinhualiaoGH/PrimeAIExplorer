from dataclasses import replace

import pytest

import scientific_theory
from kernel.exceptions import ValidationError
from scientific_theory import (
    ConsistencyState,
    CrossDiscoveryKnowledgeSynthesis,
    ExplanatoryModel,
    ScientificTheory,
    TheoryCompetitionDisposition,
    TheoryCompetitionEngine,
    TheoryCompetitionPolicy,
    TheoryCompetitionResult,
    TheoryCompetitionScore,
    TheoryConsistencyAssessment,
    TheoryFormationResult,
    validate_n4_public_api,
    validate_theory_competition_result,
)


def formed_fixture():
    import importlib.util
    from pathlib import Path

    path = Path(
        r"tests\test_phase_n3_automated_theory_formation.py"
    )
    spec = importlib.util.spec_from_file_location(
        "n3_tests_for_n4",
        path,
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    synthesis = module.synthesis()

    # Build two deterministic N3 candidates using two formation policies.
    _, theories_a, models_a, result_a = module.formed(
        module.TheoryFormationPolicy(
            strategy=module.FormationStrategy.MECHANISM_FIRST,
        )
    )
    _, theories_b, models_b, result_b = module.formed(
        module.TheoryFormationPolicy(
            strategy=module.FormationStrategy.SCOPE_FIRST,
            require_mechanism_cluster=False,
        )
    )

    theory_a = theories_a[0]
    theory_b = theories_b[0]
    model_a = models_a[0]
    model_b = models_b[0]

    # Scope-first can converge to same theory identity in simple fixture.
    # If so, alter only scientific statement/identity-preserving content
    # through dataclass reconstruction using N1 contracts.
    if theory_a.theory_sha256 == theory_b.theory_sha256:
        from scientific_theory import (
            EvidenceRelation,
            MechanismRelation,
            PredictionKind,
            TheoryAssumption,
            TheoryEvidenceLink,
            TheoryMechanism,
            TheoryPrediction,
            TheoryProvenance,
            TheoryScope,
        )
        theory_b = ScientificTheory(
            "N4-ALT-THEORY",
            "Alternative synthesized theory",
            "An alternative explanatory structure accounts for the same evidence.",
            TheoryScope(domain="prime-gap"),
            (
                TheoryAssumption(
                    "N4-ALT-ASSUMPTION",
                    "Alternative normalization remains scientifically comparable.",
                    True,
                    tuple(theory_a.provenance.discovery_artifact_sha256s),
                ),
            ),
            (
                TheoryMechanism(
                    "N4-ALT-MECHANISM",
                    "An alternative constraint links the discoveries.",
                    MechanismRelation.CONSTRAINS,
                    ("gap_js",),
                    ("alternative-constraint",),
                ),
            ),
            (
                TheoryPrediction(
                    "N4-ALT-PREDICTION",
                    "A held-out sample follows an alternative constrained pattern.",
                    "gap_js",
                    PredictionKind.NOVEL,
                    tuple(theory_a.provenance.discovery_artifact_sha256s),
                    (),
                    "The theory is challenged if the alternative constrained "
                    "pattern is absent in held-out data.",
                ),
            ),
            tuple(
                TheoryEvidenceLink(
                    f"N4-ALT-E-{i}",
                    digest,
                    EvidenceRelation.SUPPORTS,
                    0.80,
                    0.90,
                    graph,
                )
                for i, (digest, graph) in enumerate(
                    zip(
                        theory_a.provenance.discovery_artifact_sha256s,
                        theory_a.provenance.provenance_graph_sha256s,
                    ),
                    1,
                )
            ),
            TheoryProvenance(
                tuple(theory_a.provenance.discovery_artifact_sha256s),
                (synthesis.synthesis_sha256,),
                tuple(theory_a.provenance.provenance_graph_sha256s),
            ),
        )
        model_b = ExplanatoryModel(
            "N4-ALT-MODEL",
            theory_b.theory_sha256,
            tuple(theory_b.provenance.discovery_artifact_sha256s),
            0.60,
            0.85,
        )

    # Rebuild one formation result containing two candidates.
    from scientific_theory import FormedTheoryCandidate, TheoryFormationTrace
    c1 = result_a.candidates[0]
    trace2 = TheoryFormationTrace(
        synthesis.synthesis_sha256,
        result_b.policy_sha256,
        tuple(theory_b.provenance.discovery_artifact_sha256s),
        tuple(c1.trace.source_cluster_sha256s),
        tuple(c1.trace.source_relationship_sha256s),
    )
    c2 = FormedTheoryCandidate(
        "N4-FORMATION-2",
        theory_b.theory_sha256,
        model_b.model_sha256,
        tuple(c1.claim_sha256s),
        trace2,
        min(1.0, model_b.coverage),
        0.70,
    )
    result = TheoryFormationResult(
        "N4-FORMATION-RESULT",
        result_a.program_id,
        result_a.program_sha256,
        result_a.synthesis_sha256,
        result_a.policy_sha256,
        (c1, c2),
        result_a.claims,
    )
    return (theory_a, theory_b), (model_a, model_b), result


def competed(policy=None, competition_id=None):
    theories, models, result = formed_fixture()
    competition = TheoryCompetitionEngine().compete(
        formation_result=result,
        theories=theories,
        models=models,
        policy=policy,
        competition_id=competition_id,
    )
    return theories, models, result, competition


def test_public_api():
    validate_n4_public_api(scientific_theory)


def test_policy_sha():
    assert len(TheoryCompetitionPolicy().policy_sha256) == 64


def test_policy_weights_sum_to_one():
    with pytest.raises(ValidationError):
        TheoryCompetitionPolicy(weight_coverage=0.50)


def test_consistency_assessment_sha():
    item = TheoryConsistencyAssessment(
        "A",
        "1" * 64,
        "2" * 64,
        ConsistencyState.CONSISTENT,
        0.5,
        0.0,
        ("metric",),
    )
    assert len(item.assessment_sha256) == 64


def test_consistency_orientation_invariant():
    a = TheoryConsistencyAssessment(
        "A","1"*64,"2"*64,ConsistencyState.CONSISTENT,0.5,0.0
    )
    b = TheoryConsistencyAssessment(
        "B","2"*64,"1"*64,ConsistencyState.CONSISTENT,0.5,0.0
    )
    assert a.assessment_sha256 == b.assessment_sha256


def test_consistency_rejects_self():
    with pytest.raises(ValidationError):
        TheoryConsistencyAssessment(
            "A","1"*64,"1"*64,ConsistencyState.CONSISTENT,0.0,0.0
        )


def test_score_sha():
    item = TheoryCompetitionScore(
        "1"*64,0.6,0.7,0.8,0.5,1.0,0.4,0.0,0.7,
        TheoryCompetitionDisposition.COMPETITIVE,
    )
    assert len(item.score_sha256) == 64


def test_competition_requires_two_theories():
    theories, models, result = formed_fixture()
    with pytest.raises(ValidationError):
        TheoryCompetitionEngine().compete(
            formation_result=result,
            theories=(theories[0],),
            models=(models[0],),
        )


def test_competition_result_created():
    assert isinstance(competed()[3], TheoryCompetitionResult)


def test_two_scores_created():
    assert len(competed()[3].scores) == 2


def test_one_leading_theory():
    result = competed()[3]
    assert sum(
        score.disposition is TheoryCompetitionDisposition.LEADING
        for score in result.scores
    ) == 1


def test_leading_score_property():
    result = competed()[3]
    assert result.leading_score == result.scores[0]


def test_competition_sha():
    assert len(competed()[3].competition_sha256) == 64


def test_consistency_assessment_created():
    assert len(competed()[3].consistency_assessments) == 1


def test_scores_sorted_descending():
    scores = competed()[3].scores
    assert tuple(x.composite_score for x in scores) == tuple(
        sorted(
            (x.composite_score for x in scores),
            reverse=True,
        )
    )


def test_custom_competition_id_not_identity():
    a = competed(competition_id="A")[3]
    b = competed(competition_id="B")[3]
    assert a.competition_sha256 == b.competition_sha256


def test_policy_change_changes_identity():
    a = competed()[3]
    b = competed(
        TheoryCompetitionPolicy(
            weight_coverage=0.25,
            weight_support=0.20,
            weight_parsimony=0.10,
            weight_prediction_distinctiveness=0.15,
            weight_falsifiability=0.20,
            weight_provenance_independence=0.10,
        )
    )[3]
    assert a.competition_sha256 != b.competition_sha256


def test_validate_competition_result():
    _, _, formation, competition = competed()
    validate_theory_competition_result(
        formation_result=formation,
        competition_result=competition,
    )


def test_wrong_formation_result_rejected():
    _, _, formation, competition = competed()
    wrong = replace(
        formation,
        result_id="OTHER",
    )
    # External ID does not alter identity, so create a different binding.
    wrong = replace(
        wrong,
        program_sha256="e" * 64,
    )
    with pytest.raises(ValidationError):
        validate_theory_competition_result(
            formation_result=wrong,
            competition_result=competition,
        )


def test_score_set_matches_formed_theories():
    theories, _, formation, competition = competed()
    assert {
        x.theory_sha256 for x in theories
    } == {
        x.theory_sha256 for x in competition.scores
    }


def test_falsifiability_explicit():
    assert all(
        0.0 <= x.falsifiability <= 1.0
        for x in competed()[3].scores
    )


def test_parsimony_explicit():
    assert all(
        0.0 <= x.parsimony <= 1.0
        for x in competed()[3].scores
    )


def test_coverage_explicit():
    assert all(
        0.0 <= x.explanatory_coverage <= 1.0
        for x in competed()[3].scores
    )


def test_support_explicit():
    assert all(
        0.0 <= x.evidence_support <= 1.0
        for x in competed()[3].scores
    )


def test_prediction_distinctiveness_explicit():
    assert all(
        0.0 <= x.prediction_distinctiveness <= 1.0
        for x in competed()[3].scores
    )


def test_provenance_independence_explicit():
    assert all(
        0.0 <= x.provenance_independence <= 1.0
        for x in competed()[3].scores
    )


def test_competition_does_not_mutate_theories():
    theories, models, formation = formed_fixture()
    before = tuple(x.theory_sha256 for x in theories)
    TheoryCompetitionEngine().compete(
        formation_result=formation,
        theories=theories,
        models=models,
    )
    assert before == tuple(x.theory_sha256 for x in theories)


def test_result_deterministic_replay():
    assert (
        competed()[3].competition_sha256
        == competed()[3].competition_sha256
    )


def test_score_deterministic_replay():
    a = competed()[3]
    b = competed()[3]
    assert tuple(x.score_sha256 for x in a.scores) == tuple(
        x.score_sha256 for x in b.scores
    )


def test_assessment_deterministic_replay():
    a = competed()[3]
    b = competed()[3]
    assert tuple(
        x.assessment_sha256
        for x in a.consistency_assessments
    ) == tuple(
        x.assessment_sha256
        for x in b.consistency_assessments
    )


def test_no_truth_field():
    for forbidden in (
        "true_theory",
        "accepted_theory",
        "confirmed_theory",
    ):
        assert not hasattr(TheoryCompetitionResult, forbidden)


def test_to_dict_contains_leader():
    result = competed()[3]
    assert (
        result.to_dict()["leading_theory_sha256"]
        == result.leading_score.theory_sha256
    )
