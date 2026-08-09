from dataclasses import replace
import pytest
import scientific_theory
from kernel.exceptions import ValidationError
from scientific_theory import (
    CrossDiscoverySynthesisEngine, DiscoveryKnowledgeRef,
    ExplanatoryClaim, ExplanatoryClaimKind, FormationStrategy,
    TheoryFormationEngine, TheoryFormationPolicy, TheoryFormationTrace,
    validate_n3_public_api, validate_theory_formation_result,
)

def discoveries():
    return (
        DiscoveryKnowledgeRef("D1","1"*64,"a"*64,"prime-gap",("gap_js","wasserstein"),("structural-constraint",),("cross-scale",)),
        DiscoveryKnowledgeRef("D2","2"*64,"b"*64,"prime-gap",("gap_js",),("structural-constraint",),("cross-scale","normalized")),
        DiscoveryKnowledgeRef("D3","3"*64,"c"*64,"information-theory",("entropy",),("information-compression",),("local-window",)),
    )

def synthesis():
    return CrossDiscoverySynthesisEngine().synthesize(
        program_id="PROGRAM-N3", program_sha256="f"*64, discoveries=discoveries()
    )

def formed(policy=None, result_id=None):
    s = synthesis()
    theories, models, result = TheoryFormationEngine().form(
        synthesis=s, policy=policy, result_id=result_id
    )
    return s, theories, models, result

def test_public_api(): validate_n3_public_api(scientific_theory)
def test_policy_sha(): assert len(TheoryFormationPolicy().policy_sha256)==64
def test_policy_support_validation():
    with pytest.raises(ValidationError): TheoryFormationPolicy(minimum_discovery_support=1)
def test_policy_candidate_limit_validation():
    with pytest.raises(ValidationError): TheoryFormationPolicy(maximum_candidates=0)
def test_claim_sha():
    x=ExplanatoryClaim("C",ExplanatoryClaimKind.MECHANISTIC,"statement",("1"*64,"2"*64),("a"*64,))
    assert len(x.claim_sha256)==64
def test_claim_requires_two_discoveries():
    with pytest.raises(ValidationError):
        ExplanatoryClaim("C",ExplanatoryClaimKind.MECHANISTIC,"statement",("1"*64,),("a"*64,))
def test_claim_requires_cluster():
    with pytest.raises(ValidationError):
        ExplanatoryClaim("C",ExplanatoryClaimKind.MECHANISTIC,"statement",("1"*64,"2"*64),())
def test_trace_sha():
    x=TheoryFormationTrace("a"*64,"b"*64,("1"*64,"2"*64),("c"*64,))
    assert len(x.trace_sha256)==64
def test_trace_requires_two_discoveries():
    with pytest.raises(ValidationError):
        TheoryFormationTrace("a"*64,"b"*64,("1"*64,),("c"*64,))
def test_engine_forms_theory():
    assert formed()[1]
def test_engine_forms_model():
    assert formed()[2]
def test_engine_forms_result():
    assert formed()[3]
def test_theory_has_novel_prediction():
    assert all(t.novel_predictions for t in formed()[1])
def test_theory_spans_multiple_discoveries():
    assert all(len(t.provenance.discovery_artifact_sha256s)>=2 for t in formed()[1])
def test_model_binds_theory():
    _,ts,ms,_=formed(); hs={t.theory_sha256 for t in ts}; assert all(m.theory_sha256 in hs for m in ms)
def test_result_bound_to_synthesis():
    s,_,_,r=formed(); assert r.synthesis_sha256==s.synthesis_sha256
def test_result_sha():
    assert len(formed()[3].result_sha256)==64
def test_formation_sha():
    assert all(len(c.formation_sha256)==64 for c in formed()[3].candidates)
def test_custom_result_id_not_identity():
    assert formed(result_id="A")[3].result_sha256==formed(result_id="B")[3].result_sha256
def test_policy_change_changes_result():
    a=formed()[3]
    b=formed(TheoryFormationPolicy(strategy=FormationStrategy.MECHANISM_FIRST))[3]
    assert a.result_sha256!=b.result_sha256
def test_validate_result():
    s,ts,_,r=formed(); validate_theory_formation_result(synthesis=s,result=r,theories=ts)
def test_unknown_theory_rejected():
    s,_,_,r=formed()
    with pytest.raises(ValidationError):
        validate_theory_formation_result(synthesis=s,result=r,theories=())
def test_wrong_synthesis_rejected():
    s,ts,_,r=formed()
    other=CrossDiscoverySynthesisEngine().synthesize(program_id="OTHER",program_sha256="e"*64,discoveries=discoveries())
    with pytest.raises(ValidationError):
        validate_theory_formation_result(synthesis=other,result=r,theories=ts)
def test_result_to_dict_contains_sha():
    r=formed()[3]; assert r.to_dict()["result_sha256"]==r.result_sha256
def test_deterministic_result_replay():
    assert formed()[3].result_sha256==formed()[3].result_sha256
def test_deterministic_theory_replay():
    assert tuple(t.theory_sha256 for t in formed()[1])==tuple(t.theory_sha256 for t in formed()[1])
def test_deterministic_model_replay():
    assert tuple(m.model_sha256 for m in formed()[2])==tuple(m.model_sha256 for m in formed()[2])
def test_mechanism_first_strategy():
    assert formed(TheoryFormationPolicy(strategy=FormationStrategy.MECHANISM_FIRST))[1]
def test_scope_first_strategy():
    assert formed(TheoryFormationPolicy(strategy=FormationStrategy.SCOPE_FIRST,require_mechanism_cluster=False))[1]
def test_evidence_first_strategy():
    assert formed(TheoryFormationPolicy(strategy=FormationStrategy.EVIDENCE_FIRST,require_mechanism_cluster=False))[1]
