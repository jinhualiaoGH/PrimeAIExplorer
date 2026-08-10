import pytest
import scientific_theory
from kernel.exceptions import ValidationError
from scientific_theory import (
    TheoryLifecycleEngine,TheoryLifecycleEventKind,TheoryLifecyclePolicy,
    TheoryLifecycleState,validate_n6_public_api,validate_theory_lifecycle_record,
)

def engine(): return TheoryLifecycleEngine()
def started(): return engine().start(theory_id="THEORY-N6-1")
def transit(record,state,reason="transition"):
    return engine().transition(record=record,to_state=state,reason=reason).record

def revised():
    r=started()
    for s in (
        TheoryLifecycleState.COMPETING,
        TheoryLifecycleState.LEADING,
        TheoryLifecycleState.CHALLENGED,
        TheoryLifecycleState.REFINING,
        TheoryLifecycleState.REVISED,
    ):
        r=transit(r,s)
    return r

def test_public_api(): validate_n6_public_api(scientific_theory)
def test_start_is_formed(): assert started().current_state is TheoryLifecycleState.FORMED
def test_start_has_formation_event(): assert started().events[0].kind is TheoryLifecycleEventKind.FORMATION
def test_record_validates(): validate_theory_lifecycle_record(started())
def test_formed_to_competing(): assert transit(started(),TheoryLifecycleState.COMPETING).current_state is TheoryLifecycleState.COMPETING
def test_competing_to_leading():
    r=transit(started(),TheoryLifecycleState.COMPETING)
    assert transit(r,TheoryLifecycleState.LEADING).current_state is TheoryLifecycleState.LEADING
def test_leading_to_challenged():
    r=transit(started(),TheoryLifecycleState.COMPETING); r=transit(r,TheoryLifecycleState.LEADING)
    assert transit(r,TheoryLifecycleState.CHALLENGED).current_state is TheoryLifecycleState.CHALLENGED
def test_challenged_to_refining():
    r=transit(started(),TheoryLifecycleState.COMPETING); r=transit(r,TheoryLifecycleState.CHALLENGED)
    assert transit(r,TheoryLifecycleState.REFINING).current_state is TheoryLifecycleState.REFINING
def test_refining_to_revised(): assert revised().current_state is TheoryLifecycleState.REVISED
def test_revised_to_recompeting(): assert transit(revised(),TheoryLifecycleState.RECOMPETING).current_state is TheoryLifecycleState.RECOMPETING
def test_dormant_reactivation():
    r=transit(started(),TheoryLifecycleState.COMPETING); r=transit(r,TheoryLifecycleState.DORMANT)
    assert transit(r,TheoryLifecycleState.REACTIVATED).current_state is TheoryLifecycleState.REACTIVATED
def test_illegal_transition_rejected():
    with pytest.raises(ValidationError): transit(started(),TheoryLifecycleState.LEADING)
def test_rejected_terminal():
    r=transit(started(),TheoryLifecycleState.COMPETING); r=transit(r,TheoryLifecycleState.REJECTED)
    with pytest.raises(ValidationError): transit(r,TheoryLifecycleState.COMPETING)
def test_superseded_terminal():
    r=transit(started(),TheoryLifecycleState.COMPETING); r=transit(r,TheoryLifecycleState.LEADING); r=transit(r,TheoryLifecycleState.SUPERSEDED)
    with pytest.raises(ValidationError): transit(r,TheoryLifecycleState.COMPETING)
def test_reactivation_policy_blocks():
    r=transit(started(),TheoryLifecycleState.COMPETING); r=transit(r,TheoryLifecycleState.DORMANT)
    with pytest.raises(ValidationError):
        engine().transition(record=r,to_state=TheoryLifecycleState.REACTIVATED,reason="x",policy=TheoryLifecyclePolicy(allow_reactivation=False))
def test_recompetition_policy_blocks():
    with pytest.raises(ValidationError):
        engine().transition(record=revised(),to_state=TheoryLifecycleState.RECOMPETING,reason="x",policy=TheoryLifecyclePolicy(allow_recompeting_after_revision=False))
def test_sequence_contiguous():
    r=revised(); assert [x.sequence_number for x in r.events] == list(range(1,len(r.events)+1))
def test_hash_chain_contiguous():
    r=revised()
    for i in range(1,len(r.events)): assert r.events[i].parent_event_sha256 == r.events[i-1].event_sha256
def test_event_identity_deterministic(): assert started().events[0].event_sha256 == started().events[0].event_sha256
def test_lifecycle_identity_deterministic(): assert revised().lifecycle_sha256 == revised().lifecycle_sha256
def test_policy_identity_deterministic(): assert TheoryLifecyclePolicy().policy_sha256 == TheoryLifecyclePolicy().policy_sha256
def test_policy_change_changes_identity(): assert TheoryLifecyclePolicy().policy_sha256 != TheoryLifecyclePolicy(allow_reactivation=False).policy_sha256
def test_successor_requires_revised_parent():
    with pytest.raises(ValidationError):
        engine().revise_to_successor(parent_record=started(),successor_theory_id="THEORY-N6-2",reason="x")
def test_successor_lineage():
    p,s=engine().revise_to_successor(parent_record=revised(),successor_theory_id="THEORY-N6-2",reason="revision")
    assert p.successor_theory_id=="THEORY-N6-2" and s.predecessor_theory_id=="THEORY-N6-1"
def test_successor_generation_increment():
    _,s=engine().revise_to_successor(parent_record=revised(),successor_theory_id="THEORY-N6-2",reason="revision")
    assert s.generation==2
def test_successor_identity_distinct():
    with pytest.raises(ValidationError):
        engine().revise_to_successor(parent_record=revised(),successor_theory_id="THEORY-N6-1",reason="x")
def test_no_truth_lifecycle_state():
    values={s.value for s in TheoryLifecycleState}
    assert not values.intersection({"true","proven","confirmed","accepted_truth"})
