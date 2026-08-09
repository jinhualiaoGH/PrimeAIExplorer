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
    EvidenceAccumulationPolicy,
    ExperimentDesignEvaluator,
    ExperimentExecutionResult,
    ExperimentRunObservation,
    ExperimentRunResult,
    ExperimentRunStatus,
    HypothesisEvidenceLink,
    HypothesisEvolutionDisposition,
    HypothesisEvolutionEngine,
    ScientificArtifactRef,
    ScientificDiscoveryCandidate,
    ScientificDiscoveryCandidateEvaluator,
    ScientificEvidenceAccumulator,
    ScientificExperimentExecutionAdapter,
    ScientificHypothesisCompetitor,
    ScientificHypothesisKind,
)


def source():
    return ScientificArtifactRef(
        artifact_type="m2-discovery-batch",
        artifact_id="SOURCE-M6",
        artifact_sha256="a" * 64,
        role=DiscoverySourceRole.PRIMARY,
    )


def stack():
    candidate = ScientificDiscoveryCandidate(
        candidate_id="CANDIDATE-M6",
        kind=DiscoveryCandidateKind.PATTERN,
        title="M6 candidate",
        statement="Candidate for M6 execution loop.",
        scope=DiscoveryScope(
            domain="m6",
            coordinates=(("mode", "execution"),),
        ),
        sources=(source(),),
        signals=(
            DiscoverySignal(
                signal_id="SIGNAL-M6",
                metric_id="gap_js_divergence",
                value=0.25,
                strength=0.95,
            ),
        ),
        salience=0.95,
        novelty=0.90,
        reproducibility=0.95,
    )

    batch = DiscoveryCandidateBatch(
        batch_id="BATCH-M6",
        program_id="PROGRAM-M6",
        program_sha256="f" * 64,
        source_artifacts=(source(),),
        candidates=(candidate,),
    )

    ranking = ScientificDiscoveryCandidateEvaluator().evaluate(
        batch=batch,
        policy=CandidateEvaluationPolicy(),
    )

    generation = AutomatedHypothesisGenerator().generate(
        batch=batch,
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

    initial_evidence = (
        HypothesisEvidenceLink(
            "INITIAL-S",
            "b" * 64,
            structural.hypothesis_sha256,
            0.2,
            1.0,
        ),
        HypothesisEvidenceLink(
            "INITIAL-N",
            "c" * 64,
            null.hypothesis_sha256,
            0.0,
            1.0,
        ),
        HypothesisEvidenceLink(
            "INITIAL-A",
            "d" * 64,
            artifact.hypothesis_sha256,
            0.0,
            1.0,
        ),
    )

    initial_competition = ScientificHypothesisCompetitor().compete(
        generation=generation,
        hypotheses=generation.hypotheses,
        evidence_links=initial_evidence,
    )

    designs = AutomatedExperimentDesigner().design(
        generation=generation,
        competition=initial_competition,
    )

    design_result = ExperimentDesignEvaluator().evaluate(
        generation=generation,
        competition=initial_competition,
        designs=designs,
    )

    selected_sha = design_result.selected_evaluations[0].design_sha256
    selected_design = next(
        item
        for item in designs
        if item.design_sha256 == selected_sha
    )

    return (
        batch,
        ranking,
        generation,
        initial_competition,
        selected_design,
    )


def execution_plan():
    *_, design = stack()
    plan = ScientificExperimentExecutionAdapter().materialize(design)
    return design, plan


def successful_execution():
    design, plan = execution_plan()

    results = []
    for index, run in enumerate(plan.runs):
        observation = ExperimentRunObservation(
            observation_id=f"OBS-{index}",
            run_sha256=run.run_sha256,
            metric_id=run.metric_ids[0],
            value=0.8,
            reliability=0.9,
        )
        results.append(
            ExperimentRunResult(
                run_sha256=run.run_sha256,
                status=ExperimentRunStatus.SUCCEEDED,
                observations=(observation,),
                source_result_sha256=(
                    f"{index + 1:064x}"[-64:]
                ),
            )
        )

    execution = ExperimentExecutionResult(
        execution_id="EXEC-M6",
        plan_sha256=plan.plan_sha256,
        run_results=tuple(results),
    )
    return design, plan, execution


def test_plan_created():
    design, plan = execution_plan()
    assert len(plan.runs) >= 1


def test_plan_sha():
    design, plan = execution_plan()
    assert len(plan.plan_sha256) == 64


def test_run_sha():
    design, plan = execution_plan()
    assert all(len(item.run_sha256) == 64 for item in plan.runs)


def test_run_design_bound():
    design, plan = execution_plan()
    assert all(
        item.design_sha256 == design.design_sha256
        for item in plan.runs
    )


def test_plan_deterministic():
    d1, p1 = execution_plan()
    d2, p2 = execution_plan()
    assert p1.plan_sha256 == p2.plan_sha256


def test_observation_sha():
    design, plan = execution_plan()
    run = plan.runs[0]
    obs = ExperimentRunObservation(
        "O",
        run.run_sha256,
        run.metric_ids[0],
        0.5,
        1.0,
    )
    assert len(obs.observation_sha256) == 64


def test_success_requires_observation():
    design, plan = execution_plan()
    run = plan.runs[0]
    with pytest.raises(ValidationError):
        ExperimentRunResult(
            run.run_sha256,
            ExperimentRunStatus.SUCCEEDED,
            (),
            "a" * 64,
        )


def test_execution_sha():
    design, plan, execution = successful_execution()
    assert len(execution.execution_sha256) == 64


def test_all_successful():
    design, plan, execution = successful_execution()
    assert len(execution.successful_results) == len(execution.run_results)


def test_accumulation_policy_sha():
    assert len(EvidenceAccumulationPolicy().policy_sha256) == 64


def test_accumulate_evidence():
    *_, generation, initial_competition, design = stack()
    _, _, execution = successful_execution()
    evidence = ScientificEvidenceAccumulator().accumulate(
        generation=generation,
        execution=execution,
    )
    assert len(evidence) >= 1


def test_accumulated_evidence_sha():
    *_, generation, initial_competition, design = stack()
    _, _, execution = successful_execution()
    evidence = ScientificEvidenceAccumulator().accumulate(
        generation=generation,
        execution=execution,
    )
    assert all(len(item.evidence_sha256) == 64 for item in evidence)


def test_accumulation_requires_successful_runs():
    *_, generation, initial_competition, design = stack()
    design, plan = execution_plan()
    failed = tuple(
        ExperimentRunResult(
            run.run_sha256,
            ExperimentRunStatus.FAILED,
            (),
            "a" * 64,
        )
        for run in plan.runs
    )
    execution = ExperimentExecutionResult(
        "FAILED",
        plan.plan_sha256,
        failed,
    )
    with pytest.raises(ValidationError):
        ScientificEvidenceAccumulator().accumulate(
            generation=generation,
            execution=execution,
        )


def test_bad_accumulation_policy_rejected():
    *_, generation, initial_competition, design = stack()
    _, _, execution = successful_execution()
    with pytest.raises(ValidationError):
        ScientificEvidenceAccumulator().accumulate(
            generation=generation,
            execution=execution,
            policy="bad",
        )


def test_evolution_result_sha():
    *_, generation, previous, design = stack()
    _, _, execution = successful_execution()
    evidence = ScientificEvidenceAccumulator().accumulate(
        generation=generation,
        execution=execution,
    )
    evolved = HypothesisEvolutionEngine().evolve(
        generation=generation,
        accumulated_evidence=evidence,
        previous_competition=previous,
    )
    assert len(evolved.evolution_sha256) == 64


def test_evolution_records_every_hypothesis_with_evidence():
    *_, generation, previous, design = stack()
    _, _, execution = successful_execution()
    evidence = ScientificEvidenceAccumulator().accumulate(
        generation=generation,
        execution=execution,
    )
    evolved = HypothesisEvolutionEngine().evolve(
        generation=generation,
        accumulated_evidence=evidence,
        previous_competition=previous,
    )
    assert len(evolved.records) >= 1


def test_positive_execution_can_strengthen():
    *_, generation, previous, design = stack()
    _, _, execution = successful_execution()
    evidence = ScientificEvidenceAccumulator().accumulate(
        generation=generation,
        execution=execution,
    )
    evolved = HypothesisEvolutionEngine().evolve(
        generation=generation,
        accumulated_evidence=evidence,
        previous_competition=previous,
    )
    assert any(
        item.disposition
        is HypothesisEvolutionDisposition.STRENGTHENED
        for item in evolved.records
    )


def test_evolution_without_previous():
    *_, generation, previous, design = stack()
    _, _, execution = successful_execution()
    evidence = ScientificEvidenceAccumulator().accumulate(
        generation=generation,
        execution=execution,
    )
    evolved = HypothesisEvolutionEngine().evolve(
        generation=generation,
        accumulated_evidence=evidence,
    )
    assert len(evolved.records) >= 1


def test_evolution_requires_evidence():
    *_, generation, previous, design = stack()
    with pytest.raises(ValidationError):
        HypothesisEvolutionEngine().evolve(
            generation=generation,
            accumulated_evidence=(),
            previous_competition=previous,
        )


def test_execution_plan_nonmutation():
    *_, design = stack()
    before = design.design_sha256
    ScientificExperimentExecutionAdapter().materialize(design)
    assert design.design_sha256 == before


def test_execution_identity_invariant_to_result_order():
    design, plan, execution = successful_execution()
    reversed_execution = ExperimentExecutionResult(
        "EXEC-M6-B",
        plan.plan_sha256,
        tuple(reversed(execution.run_results)),
    )
    assert execution.execution_sha256 == reversed_execution.execution_sha256


def test_evidence_deterministic():
    *_, generation, previous, design = stack()
    _, _, execution = successful_execution()
    a = ScientificEvidenceAccumulator().accumulate(
        generation=generation,
        execution=execution,
    )
    b = ScientificEvidenceAccumulator().accumulate(
        generation=generation,
        execution=execution,
    )
    assert tuple(item.evidence_sha256 for item in a) == tuple(
        item.evidence_sha256 for item in b
    )


def test_evolution_deterministic():
    *_, generation, previous, design = stack()
    _, _, execution = successful_execution()
    evidence = ScientificEvidenceAccumulator().accumulate(
        generation=generation,
        execution=execution,
    )
    a = HypothesisEvolutionEngine().evolve(
        generation=generation,
        accumulated_evidence=evidence,
        previous_competition=previous,
    )
    b = HypothesisEvolutionEngine().evolve(
        generation=generation,
        accumulated_evidence=evidence,
        previous_competition=previous,
    )
    assert a.evolution_sha256 == b.evolution_sha256
