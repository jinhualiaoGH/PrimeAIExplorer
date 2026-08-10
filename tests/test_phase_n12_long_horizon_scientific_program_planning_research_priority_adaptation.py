from dataclasses import replace
import pytest
from scientific_theory import (
    ResearchPriority, ResearchPriorityState, ScientificProgramEngine,
    ScientificProgramPolicy, ScientificProgramState,
    validate_scientific_program_record,
)

def priorities():
    return (
        ResearchPriority("P-A", "adaptive discriminative experiments",
            memory_support=0.90, novelty_score=0.60, strategic_value=0.90,
            estimated_allocation=3.0, preferred_tags=("adaptive","low_cost"),
            preferred_routes=("theory_competition",)),
        ResearchPriority("P-B", "broad high-cost campaign",
            memory_support=0.30, novelty_score=0.80, strategic_value=0.50,
            estimated_allocation=7.0, avoid_tags=("high_cost",),
            preferred_routes=("theory_refinement",)),
        ResearchPriority("P-C", "novel theory family exploration",
            memory_support=0.50, novelty_score=0.95, strategic_value=0.85,
            estimated_allocation=4.0, preferred_tags=("novel",),
            preferred_routes=("theory_portfolio",)),
    )

def registered_program():
    engine = ScientificProgramEngine()
    return engine, engine.register(program_id="PROGRAM-1", memory_sha256="memory-n11", priorities=priorities())

def active_program():
    engine, program = registered_program()
    return engine, engine.start(program=program)

def test_register_creates_planned_program():
    _, program = registered_program()
    assert program.state is ScientificProgramState.PLANNED
    assert len(program.program_sha256) == 64

def test_priority_order_is_deterministic():
    engine = ScientificProgramEngine()
    program = engine.register(program_id="P", memory_sha256="M", priorities=(priorities()[2], priorities()[0], priorities()[1]))
    assert [p.priority_id for p in program.priorities] == ["P-A","P-B","P-C"]

def test_duplicate_priority_rejected():
    engine = ScientificProgramEngine()
    with pytest.raises(ValueError):
        engine.register(program_id="P", memory_sha256="M", priorities=(priorities()[0], priorities()[0]))

def test_preferred_and_avoid_tags_must_be_disjoint():
    with pytest.raises(ValueError):
        ResearchPriority("P","x",preferred_tags=("adaptive",),avoid_tags=("adaptive",))

def test_program_start():
    engine, program = registered_program()
    assert engine.start(program=program).state is ScientificProgramState.ACTIVE

def test_nonplanned_program_cannot_start():
    engine, program = active_program()
    with pytest.raises(ValueError): engine.start(program=program)

def test_pause_resume():
    engine, program = active_program()
    program = engine.pause(program=program)
    assert program.state is ScientificProgramState.PAUSED
    assert engine.resume(program=program).state is ScientificProgramState.ACTIVE

def test_pause_resume_policy_can_disable_transition():
    engine, program = active_program()
    with pytest.raises(ValueError):
        engine.pause(program=program, policy=ScientificProgramPolicy(allow_pause_resume=False))

def test_priority_score_combines_memory_novelty_strategy():
    assert ScientificProgramEngine.calculate_priority_score(memory_support=.5,novelty_score=.4,strategic_value=.3,estimated_allocation=2) == pytest.approx(1.2)

def test_cost_weight_changes_priority_score():
    assert ScientificProgramEngine.calculate_priority_score(memory_support=1,novelty_score=1,strategic_value=1,estimated_allocation=4,policy=ScientificProgramPolicy(cost_weight=.5)) == pytest.approx(1.0)

def test_adaptation_selects_highest_scoring_priorities():
    engine, program = registered_program()
    result = engine.adapt_priorities(program=program, policy=ScientificProgramPolicy(maximum_active_priorities=2))
    assert result.active_priority_ids == ("P-A","P-C")
    assert result.deferred_priority_ids == ("P-B",)

def test_adaptation_respects_total_allocation():
    engine, program = registered_program()
    result = engine.adapt_priorities(program=program, policy=ScientificProgramPolicy(maximum_total_allocation=4))
    assert result.active_priority_ids == ("P-A",)

def test_adaptation_respects_maximum_active_priorities():
    engine, program = registered_program()
    assert engine.adapt_priorities(program=program,policy=ScientificProgramPolicy(maximum_active_priorities=1)).active_priority_ids == ("P-A",)

def test_adaptation_minimum_can_make_plan_infeasible():
    engine, program = registered_program()
    with pytest.raises(ValueError):
        engine.adapt_priorities(program=program,policy=ScientificProgramPolicy(minimum_active_priorities=2,maximum_total_allocation=2))

def test_tie_break_is_deterministic():
    engine = ScientificProgramEngine()
    program = engine.register(program_id="P",memory_sha256="M",priorities=(ResearchPriority("P-B","b",memory_support=1),ResearchPriority("P-A","a",memory_support=1)))
    assert engine.adapt_priorities(program=program,policy=ScientificProgramPolicy(maximum_active_priorities=1)).active_priority_ids == ("P-A",)

def test_retired_priority_is_excluded_from_adaptation():
    engine, program = registered_program()
    program = engine.change_priority_state(program=program,priority_id="P-A",to_state=ResearchPriorityState.RETIRED,reason="retire",policy=ScientificProgramPolicy(minimum_active_priorities=0))
    assert engine.adapt_priorities(program=program,policy=ScientificProgramPolicy(maximum_active_priorities=1)).active_priority_ids == ("P-C",)

def test_retired_priority_is_terminal():
    engine, program = registered_program()
    program = engine.change_priority_state(program=program,priority_id="P-A",to_state=ResearchPriorityState.RETIRED,reason="retire",policy=ScientificProgramPolicy(minimum_active_priorities=0))
    with pytest.raises(ValueError):
        engine.change_priority_state(program=program,priority_id="P-A",to_state=ResearchPriorityState.ACTIVE,reason="restore",policy=ScientificProgramPolicy(minimum_active_priorities=0))

def test_active_program_population_floor_is_protected():
    engine, program = active_program()
    program = engine.adapt_priorities(program=program,policy=ScientificProgramPolicy(maximum_active_priorities=1)).program
    with pytest.raises(ValueError):
        engine.change_priority_state(program=program,priority_id="P-A",to_state=ResearchPriorityState.DEFERRED,reason="remove")

def test_unknown_priority_rejected():
    engine, program = registered_program()
    with pytest.raises(KeyError):
        engine.change_priority_state(program=program,priority_id="MISSING",to_state=ResearchPriorityState.ACTIVE,reason="x")

def test_metrics_report_program_structure():
    engine, program = registered_program()
    metrics = engine.adapt_priorities(program=program,policy=ScientificProgramPolicy(maximum_active_priorities=2)).metrics
    assert (metrics.priority_count,metrics.active_count,metrics.deferred_count) == (3,2,1)
    assert metrics.total_active_allocation == pytest.approx(7)

def test_program_hash_changes_on_mutation():
    engine, program = registered_program()
    assert engine.start(program=program).program_sha256 != program.program_sha256

def test_event_chain_is_linked():
    engine, program = active_program()
    validate_scientific_program_record(program)
    for i in range(1,len(program.events)):
        assert program.events[i].parent_event_sha256 == program.events[i-1].event_sha256

def test_program_can_complete_from_active():
    engine, program = active_program()
    assert engine.complete(program=program).state is ScientificProgramState.COMPLETED

def test_program_can_stop_from_active():
    engine, program = active_program()
    assert engine.stop(program=program,reason="stop").state is ScientificProgramState.STOPPED

def test_program_can_cancel_before_completion():
    engine, program = registered_program()
    assert engine.cancel(program=program,reason="withdraw").state is ScientificProgramState.CANCELLED

def test_completed_program_cannot_be_cancelled():
    engine, program = active_program()
    program = engine.complete(program=program)
    with pytest.raises(ValueError): engine.cancel(program=program,reason="late")

def test_program_policy_rejects_invalid_bounds():
    with pytest.raises(ValueError): ScientificProgramPolicy(minimum_active_priorities=3,maximum_active_priorities=2)

def test_program_policy_rejects_negative_weight():
    with pytest.raises(ValueError): ScientificProgramPolicy(cost_weight=-1)

def test_program_state_vocabulary_does_not_assert_truth():
    forbidden={"true","proven","confirmed","accepted_truth","scientifically_proven"}
    assert forbidden.isdisjoint({s.value for s in ScientificProgramState})

def test_priority_state_vocabulary_does_not_assert_truth():
    forbidden={"true","proven","confirmed","accepted_truth","scientifically_proven"}
    assert forbidden.isdisjoint({s.value for s in ResearchPriorityState})

def test_memory_support_is_not_truth_probability():
    assert ResearchPriority("P","x",memory_support=.99).state is ResearchPriorityState.PROPOSED

def test_validation_rejects_overlapping_tags_after_corruption():
    engine, program = registered_program()
    good = program.priority_map()["P-A"]
    corrupted = object.__new__(ResearchPriority)
    corrupted.__dict__.update(good.__dict__)
    object.__setattr__(corrupted, "avoid_tags", ("adaptive",))
    bad = replace(program, priorities=tuple(corrupted if p.priority_id=="P-A" else p for p in program.priorities))
    with pytest.raises(ValueError): validate_scientific_program_record(bad)

def test_adaptation_can_run_while_paused():
    engine, program = active_program()
    program = engine.pause(program=program)
    assert engine.adapt_priorities(program=program,policy=ScientificProgramPolicy(maximum_active_priorities=2)).active_priority_ids == ("P-A","P-C")

def test_adaptation_rejected_after_completion():
    engine, program = active_program()
    program = engine.complete(program=program)
    with pytest.raises(ValueError): engine.adapt_priorities(program=program)

def test_preferred_and_avoid_tags_remain_disjoint_after_adaptation():
    engine, program = registered_program()
    result = engine.adapt_priorities(program=program)
    assert all(set(p.preferred_tags).isdisjoint(p.avoid_tags) for p in result.program.priorities)

def test_long_horizon_priority_adaptation_smoke():
    engine, program = active_program()
    result = engine.adapt_priorities(program=program,policy=ScientificProgramPolicy(maximum_active_priorities=2,maximum_total_allocation=7,cost_weight=.05))
    validate_scientific_program_record(result.program)
    assert result.active_priority_ids == ("P-A","P-C")
    assert result.deferred_priority_ids == ("P-B",)
    assert result.metrics.total_active_allocation == pytest.approx(7)
