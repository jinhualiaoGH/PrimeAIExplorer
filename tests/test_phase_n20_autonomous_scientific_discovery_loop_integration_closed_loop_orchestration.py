from __future__ import annotations

import pytest

from scientific_theory import (
    AutonomousDiscoveryLoopEngine,
    DiscoveryLoopEventKind,
    DiscoveryLoopPolicy,
    DiscoveryLoopState,
    DiscoveryStage,
    LoopDecisionKind,
    validate_discovery_loop_record,
)


def registered():
    engine = AutonomousDiscoveryLoopEngine()
    loop = engine.register(
        loop_id="LOOP-1",
        scientific_memory_sha256="memory-n19",
    )
    return engine, loop


def active():
    engine, loop = registered()
    return engine, engine.start(loop=loop)


def record_full_cycle(engine, loop, *, validated=True):
    for stage in engine.STAGE_ORDER:
        evidence = stage is DiscoveryStage.CAMPAIGN_ORCHESTRATION
        loop = engine.record_stage(
            loop=loop,
            stage=stage,
            artifact_id=f"artifact-{stage.value}",
            artifact_sha256=f"sha-{stage.value}",
            validated=validated,
            evidence_bearing=evidence,
        )
    return loop


def test_01_register_planned_and_sealed():
    _, loop = registered()
    assert loop.state is DiscoveryLoopState.PLANNED
    assert len(loop.loop_sha256) == 64


def test_02_start():
    engine, loop = registered()
    assert engine.start(loop=loop).state is DiscoveryLoopState.ACTIVE


def test_03_nonplanned_cannot_start():
    engine, loop = active()
    with pytest.raises(ValueError):
        engine.start(loop=loop)


def test_04_stage_order_enforced():
    engine, loop = active()
    with pytest.raises(ValueError):
        engine.record_stage(
            loop=loop,
            stage=DiscoveryStage.THEORY_FORMATION,
            artifact_id="a",
            artifact_sha256="s",
        )


def test_05_memory_stage_first():
    engine, loop = active()
    loop = engine.record_stage(
        loop=loop,
        stage=DiscoveryStage.MEMORY,
        artifact_id="a",
        artifact_sha256="s",
    )
    assert loop.stages[0].stage is DiscoveryStage.MEMORY


def test_06_duplicate_stage_rejected():
    engine, loop = active()
    loop = engine.record_stage(
        loop=loop,
        stage=DiscoveryStage.MEMORY,
        artifact_id="a",
        artifact_sha256="s",
    )
    with pytest.raises(ValueError):
        engine.record_stage(
            loop=loop,
            stage=DiscoveryStage.MEMORY,
            artifact_id="b",
            artifact_sha256="t",
            policy=DiscoveryLoopPolicy(require_stage_order=False),
        )


def test_07_feedback_requires_evidence():
    engine, loop = active()
    stages = engine.STAGE_ORDER[:6]
    for stage in stages:
        loop = engine.record_stage(
            loop=loop,
            stage=stage,
            artifact_id=stage.value,
            artifact_sha256=stage.value,
            evidence_bearing=False,
        )
    with pytest.raises(ValueError):
        engine.record_stage(
            loop=loop,
            stage=DiscoveryStage.EVIDENCE_FEEDBACK,
            artifact_id="feedback",
            artifact_sha256="feedback",
        )


def test_08_feedback_accepts_evidence():
    engine, loop = active()
    for stage in engine.STAGE_ORDER[:6]:
        loop = engine.record_stage(
            loop=loop,
            stage=stage,
            artifact_id=stage.value,
            artifact_sha256=stage.value,
            evidence_bearing=(
                stage is DiscoveryStage.CAMPAIGN_ORCHESTRATION
            ),
        )
    loop = engine.record_stage(
        loop=loop,
        stage=DiscoveryStage.EVIDENCE_FEEDBACK,
        artifact_id="feedback",
        artifact_sha256="feedback",
    )
    assert loop.stages[-1].stage is DiscoveryStage.EVIDENCE_FEEDBACK


def test_09_record_decision():
    engine, loop = active()
    loop = engine.record_decision(
        loop=loop,
        decision_id="D1",
        kind=LoopDecisionKind.REVISE,
        rationale="revise theory",
        target_stage=DiscoveryStage.THEORY_REFINEMENT,
    )
    assert loop.decision_map()["D1"].kind is LoopDecisionKind.REVISE


def test_10_duplicate_decision_rejected():
    engine, loop = active()
    loop = engine.record_decision(
        loop=loop,
        decision_id="D1",
        kind=LoopDecisionKind.HOLD,
        rationale="hold",
    )
    with pytest.raises(ValueError):
        engine.record_decision(
            loop=loop,
            decision_id="D1",
            kind=LoopDecisionKind.HOLD,
            rationale="duplicate",
        )


def test_11_decision_hash():
    engine, loop = active()
    loop = engine.record_decision(
        loop=loop,
        decision_id="D1",
        kind=LoopDecisionKind.ADVANCE,
        rationale="advance",
    )
    assert len(loop.decision_map()["D1"].decision_sha256) == 64


def test_12_incomplete_cycle_cannot_close():
    engine, loop = active()
    with pytest.raises(ValueError):
        engine.close_cycle(loop=loop)


def test_13_unvalidated_cycle_cannot_close():
    engine, loop = active()
    loop = record_full_cycle(engine, loop, validated=False)
    with pytest.raises(ValueError):
        engine.close_cycle(loop=loop)


def test_14_validated_cycle_closes():
    engine, loop = active()
    loop = record_full_cycle(engine, loop, validated=True)
    closure = engine.close_cycle(loop=loop)
    assert len(closure.next_memory_sha256) == 64
    assert closure.metrics.loop_closed is True


def test_15_next_memory_changes():
    engine, loop = active()
    loop = record_full_cycle(engine, loop, validated=True)
    closure = engine.close_cycle(loop=loop)
    assert closure.next_memory_sha256 != loop.scientific_memory_sha256


def test_16_next_cycle_uses_memory():
    engine, loop = active()
    loop = record_full_cycle(engine, loop, validated=True)
    closure = engine.close_cycle(loop=loop)
    next_loop = engine.start_next_cycle(closure=closure)
    assert next_loop.scientific_memory_sha256 == closure.next_memory_sha256
    assert next_loop.cycle_index == 2


def test_17_max_cycles_enforced():
    engine, loop = active()
    loop = record_full_cycle(engine, loop, validated=True)
    closure = engine.close_cycle(
        loop=loop,
        policy=DiscoveryLoopPolicy(maximum_cycles=1),
    )
    with pytest.raises(ValueError):
        engine.start_next_cycle(
            closure=closure,
            policy=DiscoveryLoopPolicy(maximum_cycles=1),
        )


def test_18_pause_resume():
    engine, loop = active()
    loop = engine.pause(loop=loop)
    assert loop.state is DiscoveryLoopState.PAUSED
    loop = engine.resume(loop=loop)
    assert loop.state is DiscoveryLoopState.ACTIVE


def test_19_pause_disabled():
    engine, loop = active()
    with pytest.raises(ValueError):
        engine.pause(
            loop=loop,
            policy=DiscoveryLoopPolicy(allow_pause_resume=False),
        )


def test_20_complete():
    engine, loop = active()
    assert engine.complete(loop=loop).state is DiscoveryLoopState.COMPLETED


def test_21_stop():
    engine, loop = active()
    assert engine.stop(
        loop=loop,
        reason="stop",
    ).state is DiscoveryLoopState.STOPPED


def test_22_cancel():
    engine, loop = registered()
    assert engine.cancel(
        loop=loop,
        reason="cancel",
    ).state is DiscoveryLoopState.CANCELLED


def test_23_completed_cannot_cancel():
    engine, loop = active()
    loop = engine.complete(loop=loop)
    with pytest.raises(ValueError):
        engine.cancel(loop=loop, reason="late")


def test_24_metrics_empty():
    engine, loop = registered()
    metrics = engine.metrics(loop)
    assert metrics.stage_count == 0
    assert metrics.decision_count == 0


def test_25_metrics_full():
    engine, loop = active()
    loop = record_full_cycle(engine, loop, validated=True)
    metrics = engine.metrics(loop)
    assert metrics.stage_count == 10
    assert metrics.validated_stage_count == 10
    assert metrics.evidence_stage_count == 1


def test_26_hash_changes():
    engine, loop = registered()
    first = loop.loop_sha256
    loop = engine.start(loop=loop)
    assert loop.loop_sha256 != first


def test_27_event_chain():
    engine, loop = active()
    validate_discovery_loop_record(loop)
    assert all(
        loop.events[i].parent_event_sha256
        == loop.events[i - 1].event_sha256
        for i in range(1, len(loop.events))
    )


def test_28_stage_order_contract():
    assert AutonomousDiscoveryLoopEngine.STAGE_ORDER[0] is DiscoveryStage.MEMORY
    assert (
        AutonomousDiscoveryLoopEngine.STAGE_ORDER[-1]
        is DiscoveryStage.FEDERATED_GLOBAL_STRATEGY
    )


def test_29_truth_vocabulary_absent():
    forbidden = {
        "true",
        "proven",
        "confirmed",
        "accepted_truth",
        "scientifically_proven",
    }
    values = {x.value for x in DiscoveryLoopState}
    assert forbidden.isdisjoint(values)


def test_30_decision_vocabulary_absent_truth():
    forbidden = {"true", "proven", "confirmed"}
    values = {x.value for x in LoopDecisionKind}
    assert forbidden.isdisjoint(values)


def test_31_loop_close_does_not_complete():
    engine, loop = active()
    loop = record_full_cycle(engine, loop, validated=True)
    closure = engine.close_cycle(loop=loop)
    assert closure.loop.state is DiscoveryLoopState.ACTIVE


def test_32_validation_can_be_disabled():
    engine, loop = active()
    loop = record_full_cycle(engine, loop, validated=False)
    closure = engine.close_cycle(
        loop=loop,
        policy=DiscoveryLoopPolicy(
            require_validation_before_close=False,
        ),
    )
    assert len(closure.next_memory_sha256) == 64


def test_33_stage_order_can_be_disabled():
    engine, loop = active()
    loop = engine.record_stage(
        loop=loop,
        stage=DiscoveryStage.THEORY_FORMATION,
        artifact_id="x",
        artifact_sha256="y",
        policy=DiscoveryLoopPolicy(require_stage_order=False),
    )
    assert loop.stages[0].stage is DiscoveryStage.THEORY_FORMATION


def test_34_negative_max_cycles_rejected():
    with pytest.raises(ValueError):
        DiscoveryLoopPolicy(maximum_cycles=0)


def test_35_stage_requires_artifact_id():
    engine, loop = active()
    with pytest.raises(ValueError):
        engine.record_stage(
            loop=loop,
            stage=DiscoveryStage.MEMORY,
            artifact_id="",
            artifact_sha256="sha",
        )


def test_36_stage_requires_sha():
    engine, loop = active()
    with pytest.raises(ValueError):
        engine.record_stage(
            loop=loop,
            stage=DiscoveryStage.MEMORY,
            artifact_id="id",
            artifact_sha256="",
        )


def test_37_next_cycle_clears_stages():
    engine, loop = active()
    loop = record_full_cycle(engine, loop, validated=True)
    closure = engine.close_cycle(loop=loop)
    next_loop = engine.start_next_cycle(closure=closure)
    assert next_loop.stages == ()


def test_38_next_cycle_preserves_decisions():
    engine, loop = active()
    loop = engine.record_decision(
        loop=loop,
        decision_id="D1",
        kind=LoopDecisionKind.REVISE,
        rationale="revise",
        target_stage=DiscoveryStage.THEORY_REFINEMENT,
    )
    loop = record_full_cycle(engine, loop, validated=True)
    closure = engine.close_cycle(loop=loop)
    next_loop = engine.start_next_cycle(closure=closure)
    assert next_loop.decision_map()["D1"].kind is LoopDecisionKind.REVISE


def test_39_nonexecution_boundary():
    values = {x.value for x in DiscoveryLoopEventKind}
    assert "experiment_executed" not in values
    assert "evidence_fabricated" not in values


def test_40_closed_loop_smoke():
    engine, loop = active()

    loop = engine.record_decision(
        loop=loop,
        decision_id="D1",
        kind=LoopDecisionKind.ADVANCE,
        rationale="proceed under validated governance",
    )

    loop = record_full_cycle(engine, loop, validated=True)

    closure = engine.close_cycle(loop=loop)

    validate_discovery_loop_record(closure.loop)

    next_loop = engine.start_next_cycle(closure=closure)

    assert closure.metrics.stage_count == 10
    assert closure.metrics.validated_stage_count == 10
    assert closure.metrics.evidence_stage_count == 1
    assert closure.metrics.decision_count == 1
    assert next_loop.cycle_index == 2
    assert next_loop.scientific_memory_sha256 == closure.next_memory_sha256
