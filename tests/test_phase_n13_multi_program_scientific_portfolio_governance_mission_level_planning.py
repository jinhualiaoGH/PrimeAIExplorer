import pytest
from dataclasses import replace
from scientific_theory import (
    ProgramPortfolioState,
    ScientificMissionEngine,
    ScientificMissionPolicy,
    ScientificMissionState,
    ScientificProgramPortfolioEntry,
    validate_scientific_mission_record,
)

def programs():
    return (
        ScientificProgramPortfolioEntry('PROGRAM-A','Prime information structure discovery',strategic_value=.95,diversity_value=.70,memory_support=.90,coordination_value=.80,estimated_allocation=4.0,domains=('number_theory','ai_science'),complementary_program_ids=('PROGRAM-C',)),
        ScientificProgramPortfolioEntry('PROGRAM-B','Broad exploratory program',strategic_value=.55,diversity_value=.80,memory_support=.35,coordination_value=.30,estimated_allocation=8.0,domains=('exploration',)),
        ScientificProgramPortfolioEntry('PROGRAM-C','Scientific methodology and validation',strategic_value=.85,diversity_value=.90,memory_support=.75,coordination_value=.90,estimated_allocation=3.0,domains=('methodology','validation'),complementary_program_ids=('PROGRAM-A',)),
    )

def registered():
    e=ScientificMissionEngine(); return e,e.register(mission_id='MISSION-1',program_memory_sha256='n12-memory',programs=programs())
def active():
    e,m=registered(); return e,e.start(mission=m)

def test_register_planned_and_sealed():
    _,m=registered(); assert m.state is ScientificMissionState.PLANNED and len(m.mission_sha256)==64
def test_deterministic_order():
    e=ScientificMissionEngine(); m=e.register(mission_id='M',program_memory_sha256='S',programs=(programs()[2],programs()[0],programs()[1])); assert [p.program_id for p in m.programs]==['PROGRAM-A','PROGRAM-B','PROGRAM-C']
def test_duplicate_program_rejected():
    e=ScientificMissionEngine();
    with pytest.raises(ValueError): e.register(mission_id='M',program_memory_sha256='S',programs=(programs()[0],programs()[0]))
def test_unknown_complement_rejected():
    e=ScientificMissionEngine();
    with pytest.raises(ValueError): e.register(mission_id='M',program_memory_sha256='S',programs=(ScientificProgramPortfolioEntry('A','x',complementary_program_ids=('X',)),))
def test_self_complement_rejected():
    with pytest.raises(ValueError): ScientificProgramPortfolioEntry('A','x',complementary_program_ids=('A',))
def test_start():
    e,m=registered(); assert e.start(mission=m).state is ScientificMissionState.ACTIVE
def test_double_start_rejected():
    e,m=active();
    with pytest.raises(ValueError): e.start(mission=m)
def test_pause_resume():
    e,m=active(); m=e.pause(mission=m); assert m.state is ScientificMissionState.PAUSED; assert e.resume(mission=m).state is ScientificMissionState.ACTIVE
def test_pause_policy():
    e,m=active();
    with pytest.raises(ValueError): e.pause(mission=m,policy=ScientificMissionPolicy(allow_pause_resume=False))
def test_score():
    s=ScientificMissionEngine.calculate_portfolio_score(strategic_value=.5,diversity_value=.4,memory_support=.3,coordination_value=.2,estimated_allocation=5); assert s==pytest.approx(1.4)
def test_cost_weight():
    s=ScientificMissionEngine.calculate_portfolio_score(strategic_value=1,diversity_value=1,memory_support=1,coordination_value=1,estimated_allocation=4,policy=ScientificMissionPolicy(cost_weight=.5)); assert s==pytest.approx(2)
def test_adaptation_selects_a_c():
    e,m=registered(); r=e.adapt_portfolio(mission=m,policy=ScientificMissionPolicy(maximum_active_programs=2)); assert r.active_program_ids==('PROGRAM-A','PROGRAM-C'); assert r.deferred_program_ids==('PROGRAM-B',)
def test_allocation_limit():
    e,m=registered(); r=e.adapt_portfolio(mission=m,policy=ScientificMissionPolicy(maximum_total_allocation=4)); assert r.active_program_ids==('PROGRAM-C',)
def test_max_active():
    e,m=registered(); r=e.adapt_portfolio(mission=m,policy=ScientificMissionPolicy(maximum_active_programs=1)); assert r.active_program_ids==('PROGRAM-C',)
def test_infeasible_floor():
    e,m=registered();
    with pytest.raises(ValueError): e.adapt_portfolio(mission=m,policy=ScientificMissionPolicy(minimum_active_programs=2,maximum_total_allocation=2))
def test_tie_break():
    e=ScientificMissionEngine(); m=e.register(mission_id='M',program_memory_sha256='S',programs=(ScientificProgramPortfolioEntry('B','b',strategic_value=1),ScientificProgramPortfolioEntry('A','a',strategic_value=1))); assert e.adapt_portfolio(mission=m,policy=ScientificMissionPolicy(maximum_active_programs=1)).active_program_ids==('A',)
def test_retired_excluded():
    e,m=registered(); m=e.change_program_state(mission=m,program_id='PROGRAM-C',to_state=ProgramPortfolioState.RETIRED,reason='retire',policy=ScientificMissionPolicy(minimum_active_programs=0)); assert e.adapt_portfolio(mission=m,policy=ScientificMissionPolicy(maximum_active_programs=1)).active_program_ids==('PROGRAM-A',)
def test_retired_terminal():
    e,m=registered(); m=e.change_program_state(mission=m,program_id='PROGRAM-A',to_state=ProgramPortfolioState.RETIRED,reason='retire',policy=ScientificMissionPolicy(minimum_active_programs=0));
    with pytest.raises(ValueError): e.change_program_state(mission=m,program_id='PROGRAM-A',to_state=ProgramPortfolioState.ACTIVE,reason='restore',policy=ScientificMissionPolicy(minimum_active_programs=0))
def test_active_floor_protected():
    e,m=active(); m=e.adapt_portfolio(mission=m,policy=ScientificMissionPolicy(maximum_active_programs=1)).mission; pid=next(p.program_id for p in m.programs if p.state is ProgramPortfolioState.ACTIVE)
    with pytest.raises(ValueError): e.change_program_state(mission=m,program_id=pid,to_state=ProgramPortfolioState.DEFERRED,reason='remove')
def test_unknown_program():
    e,m=registered();
    with pytest.raises(KeyError): e.change_program_state(mission=m,program_id='X',to_state=ProgramPortfolioState.ACTIVE,reason='x')
def test_metrics():
    e,m=registered(); r=e.adapt_portfolio(mission=m,policy=ScientificMissionPolicy(maximum_active_programs=2)); assert r.metrics.program_count==3 and r.metrics.active_count==2 and r.metrics.deferred_count==1 and r.metrics.active_total_allocation==pytest.approx(7) and r.metrics.active_domain_count==4
def test_hash_changes():
    e,m=registered(); assert e.start(mission=m).mission_sha256!=m.mission_sha256
def test_event_chain():
    e,m=active(); validate_scientific_mission_record(m); assert all(m.events[i].parent_event_sha256==m.events[i-1].event_sha256 for i in range(1,len(m.events)))
def test_complete():
    e,m=active(); assert e.complete(mission=m).state is ScientificMissionState.COMPLETED
def test_stop():
    e,m=active(); assert e.stop(mission=m,reason='stop').state is ScientificMissionState.STOPPED
def test_cancel():
    e,m=registered(); assert e.cancel(mission=m,reason='withdraw').state is ScientificMissionState.CANCELLED
def test_completed_cannot_cancel():
    e,m=active(); m=e.complete(mission=m)
    with pytest.raises(ValueError): e.cancel(mission=m,reason='late')
def test_policy_bounds():
    with pytest.raises(ValueError): ScientificMissionPolicy(minimum_active_programs=3,maximum_active_programs=2)
def test_negative_weight():
    with pytest.raises(ValueError): ScientificMissionPolicy(cost_weight=-1)
def test_truth_neutral_program_states():
    f={'true','proven','confirmed','accepted_truth','scientifically_proven'}; assert f.isdisjoint({s.value for s in ProgramPortfolioState})
def test_truth_neutral_mission_states():
    f={'true','proven','confirmed','accepted_truth','scientifically_proven'}; assert f.isdisjoint({s.value for s in ScientificMissionState})
def test_high_score_not_truth():
    p=ScientificProgramPortfolioEntry('P','x',strategic_value=1,diversity_value=1,memory_support=1,coordination_value=1); assert p.state is ProgramPortfolioState.PROPOSED
def test_adaptation_while_paused():
    e,m=active(); m=e.pause(mission=m); assert e.adapt_portfolio(mission=m,policy=ScientificMissionPolicy(maximum_active_programs=2)).active_program_ids==('PROGRAM-A','PROGRAM-C')
def test_adaptation_after_complete_rejected():
    e,m=active(); m=e.complete(mission=m)
    with pytest.raises(ValueError): e.adapt_portfolio(mission=m)
def test_validation_unknown_complement_after_corruption():
    e,m=registered(); p=replace(m.program_map()['PROGRAM-A'],complementary_program_ids=('X',)); bad=replace(m,programs=tuple(p if x.program_id=='PROGRAM-A' else x for x in m.programs))
    with pytest.raises(ValueError): validate_scientific_mission_record(bad)
def test_full_mission_smoke():
    e,m=active(); r=e.adapt_portfolio(mission=m,policy=ScientificMissionPolicy(maximum_active_programs=2,maximum_total_allocation=7,cost_weight=.05)); validate_scientific_mission_record(r.mission); assert r.active_program_ids==('PROGRAM-A','PROGRAM-C') and r.deferred_program_ids==('PROGRAM-B',) and r.metrics.active_total_allocation==pytest.approx(7)
