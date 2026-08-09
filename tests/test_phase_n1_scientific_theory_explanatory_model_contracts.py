from dataclasses import replace

import pytest

import scientific_theory
from kernel.exceptions import ValidationError
from scientific_theory import (
    EvidenceRelation,
    ExplanatoryModel,
    MechanismRelation,
    PredictionKind,
    ScientificTheory,
    TheoryAssumption,
    TheoryCandidateSet,
    TheoryEvidenceLink,
    TheoryMechanism,
    TheoryPrediction,
    TheoryProvenance,
    TheoryScope,
    TheoryStatus,
    validate_n1_public_api,
    validate_scientific_theory,
    validate_theory_candidate_set,
)


def assumption():
    return TheoryAssumption(
        assumption_id="ASSUME-1",
        statement="Observed cross-scale structure is comparable under normalization.",
        testable=True,
        source_artifact_sha256s=("a" * 64,),
    )


def mechanism():
    return TheoryMechanism(
        mechanism_id="MECH-1",
        statement="A shared structural constraint transforms local event statistics.",
        relation=MechanismRelation.CONSTRAINS,
        input_concepts=("local-gap-geometry",),
        output_concepts=("cross-scale-separation",),
    )


def novel_prediction():
    return TheoryPrediction(
        prediction_id="PRED-NOVEL-1",
        statement="A held-out scale should preserve the normalized structural separation.",
        metric_id="gap_js_divergence",
        kind=PredictionKind.NOVEL,
        derivation_evidence_sha256s=("b" * 64,),
        validation_evidence_sha256s=(),
        falsification_condition=(
            "Reject the prediction if the held-out divergence collapses "
            "to the baseline tolerance."
        ),
    )


def evidence():
    return TheoryEvidenceLink(
        evidence_id="EVID-1",
        evidence_sha256="c" * 64,
        relation=EvidenceRelation.SUPPORTS,
        strength=0.85,
        reliability=0.90,
        source_provenance_graph_sha256="d" * 64,
    )


def provenance():
    return TheoryProvenance(
        discovery_artifact_sha256s=(
            "1" * 64,
            "2" * 64,
            "3" * 64,
        ),
        hypothesis_sha256s=("4" * 64,),
        provenance_graph_sha256s=("d" * 64,),
    )


def theory(theory_id="THEORY-1"):
    return ScientificTheory(
        theory_id=theory_id,
        title="Cross-scale structural constraint theory",
        statement=(
            "Several independently observed structures arise from a "
            "shared normalized constraint."
        ),
        scope=TheoryScope(
            domain="prime-gap-geometry",
            coordinates=(
                ("representation", "normalized-gap"),
                ("scale", "cross-scale"),
            ),
        ),
        assumptions=(assumption(),),
        mechanisms=(mechanism(),),
        predictions=(novel_prediction(),),
        evidence_links=(evidence(),),
        provenance=provenance(),
        status=TheoryStatus.PROPOSED,
    )


def model(t=None):
    t = theory() if t is None else t
    return ExplanatoryModel(
        model_id="MODEL-1",
        theory_sha256=t.theory_sha256,
        explained_artifact_sha256s=(
            "1" * 64,
            "2" * 64,
        ),
        coverage=0.80,
        parsimony=0.75,
    )


def candidate_set():
    t = theory()
    return TheoryCandidateSet(
        candidate_set_id="THEORY-SET-N1",
        program_id="PROGRAM-N1",
        program_sha256="f" * 64,
        theories=(t,),
        models=(model(t),),
    )


def test_public_api():
    validate_n1_public_api(scientific_theory)


def test_assumption_sha():
    assert len(assumption().assumption_sha256) == 64


def test_assumption_source_normalized():
    item = TheoryAssumption(
        "A",
        "statement",
        True,
        ("A" * 64,),
    )
    assert item.source_artifact_sha256s == ("a" * 64,)


def test_mechanism_sha():
    assert len(mechanism().mechanism_sha256) == 64


def test_mechanism_requires_input():
    with pytest.raises(ValidationError):
        TheoryMechanism(
            "M",
            "statement",
            MechanismRelation.CAUSES,
            (),
            ("out",),
        )


def test_mechanism_requires_output():
    with pytest.raises(ValidationError):
        TheoryMechanism(
            "M",
            "statement",
            MechanismRelation.CAUSES,
            ("in",),
            (),
        )


def test_prediction_sha():
    assert len(novel_prediction().prediction_sha256) == 64


def test_prediction_requires_derivation_evidence():
    with pytest.raises(ValidationError):
        replace(
            novel_prediction(),
            derivation_evidence_sha256s=(),
        )


def test_novel_prediction_requires_falsification_condition():
    with pytest.raises(ValidationError):
        replace(
            novel_prediction(),
            falsification_condition="",
        )


def test_prediction_derivation_validation_must_be_disjoint():
    with pytest.raises(ValidationError):
        replace(
            novel_prediction(),
            validation_evidence_sha256s=("b" * 64,),
        )


def test_prediction_independent_validation_false_initially():
    assert not novel_prediction().independently_validated


def test_prediction_independent_validation_true_when_held_out():
    item = replace(
        novel_prediction(),
        validation_evidence_sha256s=("e" * 64,),
    )
    assert item.independently_validated


def test_evidence_link_sha():
    assert len(evidence().link_sha256) == 64


def test_evidence_strength_bounds():
    with pytest.raises(ValidationError):
        replace(evidence(), strength=1.1)


def test_evidence_reliability_bounds():
    with pytest.raises(ValidationError):
        replace(evidence(), reliability=-0.1)


def test_provenance_requires_multiple_discoveries():
    with pytest.raises(ValidationError):
        TheoryProvenance(
            discovery_artifact_sha256s=("1" * 64,),
            hypothesis_sha256s=("4" * 64,),
            provenance_graph_sha256s=("d" * 64,),
        )


def test_provenance_requires_hypothesis():
    with pytest.raises(ValidationError):
        TheoryProvenance(
            discovery_artifact_sha256s=("1" * 64, "2" * 64),
            hypothesis_sha256s=(),
            provenance_graph_sha256s=("d" * 64,),
        )


def test_provenance_requires_graph():
    with pytest.raises(ValidationError):
        TheoryProvenance(
            discovery_artifact_sha256s=("1" * 64, "2" * 64),
            hypothesis_sha256s=("4" * 64,),
            provenance_graph_sha256s=(),
        )


def test_theory_sha():
    assert len(theory().theory_sha256) == 64


def test_theory_requires_assumptions():
    with pytest.raises(ValidationError):
        replace(theory(), assumptions=())


def test_theory_requires_mechanisms():
    with pytest.raises(ValidationError):
        replace(theory(), mechanisms=())


def test_theory_requires_predictions():
    with pytest.raises(ValidationError):
        replace(theory(), predictions=())


def test_theory_requires_evidence():
    with pytest.raises(ValidationError):
        replace(theory(), evidence_links=())


def test_theory_requires_novel_prediction():
    retro = TheoryPrediction(
        "P-RETRO",
        "Existing observation is reconstructed.",
        "metric",
        PredictionKind.RETRODICTIVE,
        ("b" * 64,),
    )
    with pytest.raises(ValidationError):
        replace(theory(), predictions=(retro,))


def test_theory_external_id_not_identity():
    a = theory("A")
    b = theory("B")
    assert a.theory_sha256 == b.theory_sha256


def test_theory_status_affects_identity():
    a = theory()
    b = replace(a, status=TheoryStatus.CHALLENGED)
    assert a.theory_sha256 != b.theory_sha256


def test_theory_order_invariant():
    a1 = assumption()
    a2 = TheoryAssumption(
        "ASSUME-2",
        "A second explicit assumption.",
        False,
        ("e" * 64,),
    )
    t1 = replace(theory(), assumptions=(a1, a2))
    t2 = replace(theory(), assumptions=(a2, a1))
    assert t1.theory_sha256 == t2.theory_sha256


def test_novel_predictions_property():
    assert len(theory().novel_predictions) == 1


def test_validate_theory():
    validate_scientific_theory(theory())


def test_unknown_evidence_graph_rejected():
    t = replace(
        theory(),
        evidence_links=(
            replace(
                evidence(),
                source_provenance_graph_sha256="e" * 64,
            ),
        ),
    )
    with pytest.raises(ValidationError):
        validate_scientific_theory(t)


def test_model_sha():
    assert len(model().model_sha256) == 64


def test_model_requires_multiple_artifacts():
    t = theory()
    with pytest.raises(ValidationError):
        ExplanatoryModel(
            "M",
            t.theory_sha256,
            ("1" * 64,),
            0.5,
            0.5,
        )


def test_model_coverage_bounds():
    with pytest.raises(ValidationError):
        replace(model(), coverage=1.1)


def test_model_parsimony_bounds():
    with pytest.raises(ValidationError):
        replace(model(), parsimony=-0.1)


def test_candidate_set_sha():
    assert len(candidate_set().candidate_set_sha256) == 64


def test_candidate_set_requires_theory():
    cs = candidate_set()
    with pytest.raises(ValidationError):
        replace(cs, theories=())


def test_candidate_set_requires_model():
    cs = candidate_set()
    with pytest.raises(ValidationError):
        replace(cs, models=())


def test_candidate_set_unknown_theory_model_rejected():
    cs = candidate_set()
    bad_model = replace(
        cs.models[0],
        theory_sha256="e" * 64,
    )
    with pytest.raises(ValidationError):
        replace(cs, models=(bad_model,))


def test_candidate_set_order_invariant():
    t1 = theory("T1")
    t2 = replace(
        theory("T2"),
        title="Alternative theory",
        statement="An alternative explanatory structure.",
    )
    m1 = model(t1)
    m2 = ExplanatoryModel(
        "M2",
        t2.theory_sha256,
        ("1" * 64, "3" * 64),
        0.70,
        0.85,
    )
    a = TheoryCandidateSet(
        "SET-A",
        "P",
        "f" * 64,
        (t1, t2),
        (m1, m2),
    )
    b = TheoryCandidateSet(
        "SET-B",
        "P",
        "f" * 64,
        (t2, t1),
        (m2, m1),
    )
    assert a.candidate_set_sha256 == b.candidate_set_sha256


def test_candidate_set_external_id_not_identity():
    a = candidate_set()
    b = replace(a, candidate_set_id="OTHER")
    assert a.candidate_set_sha256 == b.candidate_set_sha256


def test_validate_candidate_set():
    validate_theory_candidate_set(candidate_set())


def test_model_cannot_claim_unfrozen_artifact():
    cs = candidate_set()
    bad_model = replace(
        cs.models[0],
        explained_artifact_sha256s=(
            "1" * 64,
            "9" * 64,
        ),
    )
    bad = replace(cs, models=(bad_model,))
    with pytest.raises(ValidationError):
        validate_theory_candidate_set(bad)


def test_theory_to_dict_contains_sha():
    t = theory()
    assert t.to_dict()["theory_sha256"] == t.theory_sha256


def test_candidate_set_to_dict_contains_sha():
    cs = candidate_set()
    assert (
        cs.to_dict()["candidate_set_sha256"]
        == cs.candidate_set_sha256
    )


def test_theory_deterministic_replay():
    assert theory().theory_sha256 == theory().theory_sha256


def test_candidate_set_deterministic_replay():
    assert (
        candidate_set().candidate_set_sha256
        == candidate_set().candidate_set_sha256
    )
