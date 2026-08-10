import pytest
from scientific_theory import (
    InstitutionalAdaptationKind, InstitutionalObjectiveAdaptationResult,
    InstitutionalStrategyEngine, InstitutionalStrategyPolicy,
    InstitutionalStrategyState, StrategicObjective, StrategicObjectiveState,
    validate_institutional_strategy_record,
)

def objectives():
    return (
        StrategicObjective("OBJECTIVE-A","Advance prime information science",evidence_support=.95,institutional_alignment=.95,novelty_value=.75,resilience_value=.85,coordination_value=.90,estimated_allocation=5.0,supporting_mission_ids=("MISSION-A","MISSION-C"),preferred_domains=("number_theory","ai_science")),
        StrategicObjective("OBJECTIVE-B","Broad exploratory expansion",evidence_support=.40,institutional_alignment=.55,novelty_value=.90,resilience_value=.45,coordination_value=.35,estimated_allocation=9.0,supporting_mission_ids=("MISSION-B",),preferred_domains=("exploration",)),
        StrategicObjective("OBJECTIVE-C","Strengthen scientific methodology and validation",evidence_support=.85,institutional_alignment=.90,novelty_value=.70,resilience_value=.95,coordination_value=.95,estimated_allocation=4.0,supporting_mission_ids=("MISSION-A","MISSION-C"),preferred_domains=("methodology","validation")),
    )

def registered():
    e=InstitutionalStrategyEngine()
    return e,e.register(strategy_id="STRATEGY-1",institution_sha256="institution-n14",objectives=objectives())

def active():
    e,s=registered(); return e,e.activate(strategy=s)

def test_01_register_draft_and_hash(): _,s=registered(); assert s.state is InstitutionalStrategyState.DRAFT and len(s.strategy_sha256)==64
def test_02_deterministic_order():
    e=InstitutionalStrategyEngine(); s=e.register(strategy_id="S",institution_sha256="I",objectives=(objectives()[2],objectives()[0],objectives()[1])); assert [o.objective_id for o in s.objectives]==["OBJECTIVE-A","OBJECTIVE-B","OBJECTIVE-C"]
def test_03_duplicate_objective_rejected():
    e=InstitutionalStrategyEngine()
    with pytest.raises(ValueError): e.register(strategy_id="S",institution_sha256="I",objectives=(objectives()[0],objectives()[0]))
def test_04_domain_overlap_rejected():
    with pytest.raises(ValueError): StrategicObjective("O","x",preferred_domains=("a",),avoid_domains=("a",))
def test_05_activate(): e,s=registered(); assert e.activate(strategy=s).state is InstitutionalStrategyState.ACTIVE
def test_06_non_draft_cannot_activate():
    e,s=active()
    with pytest.raises(ValueError): e.activate(strategy=s)
def test_07_pause_resume():
    e,s=active(); s=e.pause(strategy=s); assert s.state is InstitutionalStrategyState.PAUSED; assert e.resume(strategy=s).state is InstitutionalStrategyState.ACTIVE
def test_08_pause_policy():
    e,s=active()
    with pytest.raises(ValueError): e.pause(strategy=s,policy=InstitutionalStrategyPolicy(allow_pause_resume=False))
def test_09_score_default():
    score=InstitutionalStrategyEngine.calculate_objective_score(evidence_support=.5,institutional_alignment=.4,novelty_value=.3,resilience_value=.2,coordination_value=.1,estimated_allocation=5); assert score==pytest.approx(1.5)
def test_10_score_cost():
    score=InstitutionalStrategyEngine.calculate_objective_score(evidence_support=1,institutional_alignment=1,novelty_value=1,resilience_value=1,coordination_value=1,estimated_allocation=4,policy=InstitutionalStrategyPolicy(cost_weight=.5)); assert score==pytest.approx(3.0)
def test_11_adapt_top_two():
    e,s=registered(); r=e.adapt_objectives(strategy=s,policy=InstitutionalStrategyPolicy(maximum_active_objectives=2)); assert r.active_objective_ids==("OBJECTIVE-A","OBJECTIVE-C") and r.deferred_objective_ids==("OBJECTIVE-B",)
def test_12_allocation_limit():
    e,s=registered(); r=e.adapt_objectives(strategy=s,policy=InstitutionalStrategyPolicy(maximum_total_allocation=4)); assert r.active_objective_ids==("OBJECTIVE-C",)
def test_13_maximum_active():
    e,s=registered(); r=e.adapt_objectives(strategy=s,policy=InstitutionalStrategyPolicy(maximum_active_objectives=1)); assert r.active_objective_ids==("OBJECTIVE-A",)
def test_14_infeasible_floor():
    e,s=registered()
    with pytest.raises(ValueError): e.adapt_objectives(strategy=s,policy=InstitutionalStrategyPolicy(minimum_active_objectives=2,maximum_total_allocation=2))
def test_15_tie_break():
    e=InstitutionalStrategyEngine(); s=e.register(strategy_id="S",institution_sha256="I",objectives=(StrategicObjective("B","b",evidence_support=1),StrategicObjective("A","a",evidence_support=1))); assert e.adapt_objectives(strategy=s,policy=InstitutionalStrategyPolicy(maximum_active_objectives=1)).active_objective_ids==("A",)
def test_16_completed_excluded():
    e,s=registered(); s=e.change_objective_state(strategy=s,objective_id="OBJECTIVE-C",to_state=StrategicObjectiveState.COMPLETED,reason="done",policy=InstitutionalStrategyPolicy(minimum_active_objectives=0)); assert e.adapt_objectives(strategy=s,policy=InstitutionalStrategyPolicy(maximum_active_objectives=1)).active_objective_ids==("OBJECTIVE-A",)
def test_17_retired_terminal():
    e,s=registered(); s=e.change_objective_state(strategy=s,objective_id="OBJECTIVE-A",to_state=StrategicObjectiveState.RETIRED,reason="retire",policy=InstitutionalStrategyPolicy(minimum_active_objectives=0))
    with pytest.raises(ValueError): e.change_objective_state(strategy=s,objective_id="OBJECTIVE-A",to_state=StrategicObjectiveState.ACTIVE,reason="restore",policy=InstitutionalStrategyPolicy(minimum_active_objectives=0))
def test_18_completed_terminal():
    e,s=registered(); s=e.change_objective_state(strategy=s,objective_id="OBJECTIVE-A",to_state=StrategicObjectiveState.COMPLETED,reason="done",policy=InstitutionalStrategyPolicy(minimum_active_objectives=0))
    with pytest.raises(ValueError): e.change_objective_state(strategy=s,objective_id="OBJECTIVE-A",to_state=StrategicObjectiveState.ACTIVE,reason="restore",policy=InstitutionalStrategyPolicy(minimum_active_objectives=0))
def test_19_active_floor_protected():
    e,s=active(); s=e.adapt_objectives(strategy=s,policy=InstitutionalStrategyPolicy(maximum_active_objectives=1)).strategy
    oid=next(o.objective_id for o in s.objectives if o.state is StrategicObjectiveState.ACTIVE)
    with pytest.raises(ValueError): e.change_objective_state(strategy=s,objective_id=oid,to_state=StrategicObjectiveState.DEFERRED,reason="remove")
def test_20_unknown_objective():
    e,s=registered()
    with pytest.raises(KeyError): e.change_objective_state(strategy=s,objective_id="MISSING",to_state=StrategicObjectiveState.ACTIVE,reason="x")
def test_21_change_requires_two_missions():
    e,s=active()
    with pytest.raises(ValueError): e.propose_adaptation(strategy=s,proposal_id="P1",kind=InstitutionalAdaptationKind.REBALANCE,rationale="change",supporting_mission_ids=("MISSION-A",))
def test_22_continue_one_mission():
    e,s=active(); s=e.propose_adaptation(strategy=s,proposal_id="P1",kind=InstitutionalAdaptationKind.CONTINUE,rationale="continue",supporting_mission_ids=("MISSION-A",)); assert s.proposal_map()["P1"].kind is InstitutionalAdaptationKind.CONTINUE
def test_23_multi_mission_change():
    e,s=active(); s=e.propose_adaptation(strategy=s,proposal_id="P1",kind=InstitutionalAdaptationKind.REBALANCE,rationale="rebalance",supporting_mission_ids=("MISSION-C","MISSION-A"),target_objective_ids=("OBJECTIVE-C","OBJECTIVE-A")); p=s.proposal_map()["P1"]; assert p.supporting_mission_ids==("MISSION-A","MISSION-C") and len(p.proposal_sha256)==64 and s.state is InstitutionalStrategyState.ADAPTING
def test_24_duplicate_proposal():
    e,s=active(); s=e.propose_adaptation(strategy=s,proposal_id="P1",kind=InstitutionalAdaptationKind.CONTINUE,rationale="c",supporting_mission_ids=("MISSION-A",))
    with pytest.raises(ValueError): e.propose_adaptation(strategy=s,proposal_id="P1",kind=InstitutionalAdaptationKind.CONTINUE,rationale="d",supporting_mission_ids=("MISSION-A",))
def test_25_unknown_target():
    e,s=active()
    with pytest.raises(ValueError): e.propose_adaptation(strategy=s,proposal_id="P1",kind=InstitutionalAdaptationKind.REBALANCE,rationale="x",supporting_mission_ids=("MISSION-A","MISSION-C"),target_objective_ids=("MISSING",))
def test_26_apply_continue():
    e,s=active(); s=e.propose_adaptation(strategy=s,proposal_id="P1",kind=InstitutionalAdaptationKind.CONTINUE,rationale="c",supporting_mission_ids=("MISSION-A",)); assert e.apply_adaptation(strategy=s,proposal_id="P1").state is InstitutionalStrategyState.ACTIVE
def test_27_apply_pause():
    e,s=active(); s=e.propose_adaptation(strategy=s,proposal_id="P1",kind=InstitutionalAdaptationKind.PAUSE,rationale="p",supporting_mission_ids=("MISSION-A","MISSION-C")); assert e.apply_adaptation(strategy=s,proposal_id="P1").state is InstitutionalStrategyState.PAUSED
def test_28_apply_retire():
    e,s=active(); s=e.propose_adaptation(strategy=s,proposal_id="P1",kind=InstitutionalAdaptationKind.RETIRE,rationale="r",supporting_mission_ids=("MISSION-A","MISSION-C")); assert e.apply_adaptation(strategy=s,proposal_id="P1").state is InstitutionalStrategyState.RETIRED
def test_29_unknown_proposal():
    e,s=active()
    with pytest.raises(KeyError): e.apply_adaptation(strategy=s,proposal_id="MISSING")
def test_30_metrics():
    e,s=registered(); m=e.adapt_objectives(strategy=s,policy=InstitutionalStrategyPolicy(maximum_active_objectives=2)).metrics; assert (m.objective_count,m.active_count,m.deferred_count,m.active_total_allocation,m.active_domain_count)==(3,2,1,9.0,4)
def test_31_hash_changes():
    e,s=registered(); assert e.activate(strategy=s).strategy_sha256!=s.strategy_sha256
def test_32_event_chain():
    e,s=active(); validate_institutional_strategy_record(s); assert all(s.events[i].parent_event_sha256==s.events[i-1].event_sha256 for i in range(1,len(s.events)))
def test_33_supersede():
    e,s=active(); assert e.supersede(strategy=s,reason="new").state is InstitutionalStrategyState.SUPERSEDED
def test_34_retire():
    e,s=active(); assert e.retire(strategy=s,reason="retire").state is InstitutionalStrategyState.RETIRED
def test_35_invalid_policy_bounds():
    with pytest.raises(ValueError): InstitutionalStrategyPolicy(minimum_active_objectives=3,maximum_active_objectives=2)
def test_36_negative_weight():
    with pytest.raises(ValueError): InstitutionalStrategyPolicy(cost_weight=-1)
def test_37_zero_change_support():
    with pytest.raises(ValueError): InstitutionalStrategyPolicy(minimum_supporting_missions_for_change=0)
def test_38_truth_boundary():
    forbidden={"true","proven","confirmed","accepted_truth","scientifically_proven"}; assert forbidden.isdisjoint({x.value for x in InstitutionalStrategyState}|{x.value for x in StrategicObjectiveState})
def test_39_paused_adaptation():
    e,s=active(); s=e.pause(strategy=s); assert e.adapt_objectives(strategy=s,policy=InstitutionalStrategyPolicy(maximum_active_objectives=2)).active_objective_ids==("OBJECTIVE-A","OBJECTIVE-C")
def test_40_long_horizon_smoke():
    e,s=active(); r=e.adapt_objectives(strategy=s,policy=InstitutionalStrategyPolicy(maximum_active_objectives=2,maximum_total_allocation=9,cost_weight=.05)); s=r.strategy
    s=e.propose_adaptation(strategy=s,proposal_id="P1",kind=InstitutionalAdaptationKind.REBALANCE,rationale="repeated mission evidence",supporting_mission_ids=("MISSION-A","MISSION-C"),target_objective_ids=("OBJECTIVE-A","OBJECTIVE-C"))
    s=e.apply_adaptation(strategy=s,proposal_id="P1"); validate_institutional_strategy_record(s)
    assert isinstance(r,InstitutionalObjectiveAdaptationResult) and r.active_objective_ids==("OBJECTIVE-A","OBJECTIVE-C") and s.state is InstitutionalStrategyState.ACTIVE
