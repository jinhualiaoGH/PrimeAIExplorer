# PrimeAIExplorer Phase M6 — Experiment Execution, Evidence Accumulation & Hypothesis Evolution

## Purpose

M6 closes the empirical loop begun in M5.

M5 creates discriminating scientific experiment designs.

M6 materializes those designs into deterministic run specifications, accepts
validated run observations, accumulates new hypothesis evidence, and evolves
the hypothesis competition state.

## Architectural position

    M4 hypotheses
        ↓
    M5 discriminating experiment design
        ↓
    M6 execution plan
        ↓
    run observations
        ↓
    evidence accumulation
        ↓
    hypothesis competition replay
        ↓
    hypothesis evolution

## Reuse of Phase K

M6 does not create a second generic execution stack.

Its execution contracts are scientific-discovery contracts above the already
proven Phase K durable execution architecture.

The intended integration boundary is:

    M5 ScientificExperimentDesign
        ↓
    M6 ScientificExperimentExecutionAdapter
        ↓
    Phase K campaign/run-graph/execution infrastructure
        ↓
    validated execution result
        ↓
    M6 evidence accumulation

The M6 package therefore focuses on scientific semantics and deterministic
provenance rather than duplicating dispatch, retry, checkpoint, or resume logic.

## Execution contracts

### ExperimentRunSpec

Binds:

- experiment design SHA,
- replicate number,
- factor assignments,
- metric IDs.

Each run has deterministic `run_sha256`.

### ExperimentExecutionPlan

Binds a design SHA to a canonical set of run specifications.

It produces `plan_sha256`.

### ExperimentRunObservation

Represents a validated scientific measurement from an executed run.

It binds:

- run SHA,
- metric ID,
- value,
- reliability.

### ExperimentRunResult

Represents terminal run status plus immutable observations and the underlying
source-result SHA.

Successful runs require observations.

### ExperimentExecutionResult

Aggregates all terminal run results and produces `execution_sha256`.

## Evidence accumulation

`ScientificEvidenceAccumulator` converts successful run observations into
M4-compatible `HypothesisEvidenceLink` values.

The accumulation policy controls:

- minimum successful runs,
- support scaling.

Evidence retains:

- execution identity,
- hypothesis identity,
- prediction identity,
- metric,
- mean observation,
- reliability.

## Hypothesis evolution

`HypothesisEvolutionEngine` replays M4 hypothesis competition using the new M6
evidence.

Each hypothesis receives one of:

- STRENGTHENED
- WEAKENED
- UNRESOLVED

The disposition is based on change in competition score relative to the
previous hypothesis competition state.

If there is no previous state, the current SUPPORT / HOLD / REJECT state is
mapped to strengthened / unresolved / weakened respectively.

## Determinism

M6 canonicalizes:

- run specification order,
- run-result order,
- observation order,
- accumulated evidence order,
- evolution records.

Human-facing execution and evolution IDs do not control scientific identity.

## Scientific boundary

M6 still does not declare permanent scientific truth.

It updates the state of competing hypotheses using new experiment-derived
evidence.

A hypothesis may strengthen, weaken, or remain unresolved.

## Phase M roadmap

    M1  Discovery Candidate Contracts
    M2  Candidate Extraction & Synthesis
    M3  Candidate Evaluation & Ranking
    M4  Hypothesis Generation & Competition
    M5  Discriminating Experiment Design
    M6  Experiment Execution, Evidence & Hypothesis Evolution
    M7  Discovery Provenance / Scientific Knowledge Graph
    M8  Autonomous Scientific Discovery Integration & Freeze

## Principle

Scientific autonomy requires a closed loop:

    observe
      → hypothesize
      → discriminate
      → execute
      → measure
      → update belief
      → design again.
