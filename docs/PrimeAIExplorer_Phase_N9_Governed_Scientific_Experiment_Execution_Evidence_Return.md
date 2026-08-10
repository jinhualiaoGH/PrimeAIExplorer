# PrimeAIExplorer Phase N9 — Governed Scientific Experiment Execution & Evidence Return

## 1. Purpose

Phase N9 closes the planning-to-observation loop introduced by N8. N9 governs the
execution lifecycle of a selected scientific experiment, captures observations, packages
them as evidence, validates provenance, and returns the evidence envelope to the
scientific reasoning layer.

N9 does not interpret the scientific meaning of returned evidence and does not assert
that any theory is true, proven, confirmed, or falsified.

## 2. Architectural position

N1 — Scientific Theory / Explanatory Model Contracts  
N2 — Cross-Discovery Knowledge Synthesis  
N3 — Automated Theory Formation  
N4 — Theory Competition / Consistency / Falsifiability  
N5 — Automated Theory Refinement / Evolution  
N6 — Autonomous Theory Lifecycle  
N7 — Scientific Theory Portfolio & Population Dynamics  
N8 — Autonomous Scientific Experiment Strategy & Discriminative Evidence Planning  
**N9 — Governed Scientific Experiment Execution & Evidence Return**

## 3. Core responsibilities

N9 provides:

1. immutable execution-plan contracts;
2. governed execution lifecycle states;
3. observation capture during active execution;
4. resource-budget enforcement;
5. duplicate-observation protection;
6. controlled completion/failure/cancellation semantics;
7. deterministic evidence-envelope construction;
8. evidence validation/rejection/return states;
9. provenance-preserving event chains;
10. deterministic execution hashing;
11. execution and evidence validation;
12. execution metrics;
13. explicit restart policy controls;
14. strict truth-neutral boundaries;
15. a public API validation contract.

## 4. Execution state semantics

N9 execution states are:

- `planned`
- `running`
- `completed`
- `failed`
- `cancelled`

These describe operational execution status only.

## 5. Evidence-return semantics

N9 evidence states are:

- `captured`
- `validated`
- `returned`
- `rejected`

`returned` means that the evidence envelope is ready for consumption by the scientific
reasoning layers. It does not mean the evidence proves or disproves a theory.

## 6. Observation boundary

Observations may only be recorded while an execution is `running`.

Each observation carries:

- observation identifier;
- execution identifier;
- payload SHA-256;
- summary;
- resource cost;
- metadata.

The payload itself remains outside N9. N9 records its immutable digest and provenance.

## 7. Resource governance

An execution plan may specify a resource budget. Observation capture is rejected if the
cumulative recorded resource cost would exceed that budget.

This is execution accounting, not scientific utility scoring; N8 remains responsible for
experiment selection strategy.

## 8. Failure and restart policy

Failure and cancellation are explicit terminal-like execution outcomes. Restart after
failure or cancellation is blocked by default and requires explicit policy permission.

Completed executions cannot be restarted.

## 9. Evidence-return boundary

The default policy requires:

1. execution completion;
2. at least one observation before completion;
3. evidence capture;
4. evidence validation;
5. evidence return.

A policy may explicitly relax the observation or validation requirements, but N9 never
silently weakens them.

## 10. Scientific truth boundary

N9 records only operational facts:

- an execution was planned;
- it ran;
- observations were recorded;
- it completed, failed, or was cancelled;
- an evidence envelope was captured, validated, returned, or rejected.

N9 does not state:

- a theory is true;
- a theory is proven;
- a theory is confirmed;
- an experiment scientifically validates a theory;
- an experiment scientifically falsifies a theory.

Those interpretations remain responsibilities of the existing scientific reasoning
layers.

## 11. Provenance

Each execution mutation appends an event containing:

- sequence;
- event kind;
- execution identifier;
- detail;
- parent-event SHA-256;
- event SHA-256.

The entire execution record receives a deterministic SHA-256 seal.

## 12. Frozen N9 six-path boundary

The intended N9 release boundary is exactly:

- `docs/PrimeAIExplorer_Phase_N9_Governed_Scientific_Experiment_Execution_Evidence_Return.md`
- `scientific_theory/__init__.py`
- `scientific_theory/experiment_execution_contracts.py`
- `scientific_theory/experiment_execution_engine.py`
- `scientific_theory/experiment_execution_validation.py`
- `tests/test_phase_n9_governed_scientific_experiment_execution_evidence_return.py`

The installer script is temporary and must be removed before freeze.

## 13. Non-goals

N9 does not:

- choose which experiment should be run;
- call external laboratories, APIs, models, or hardware directly;
- infer theory truth from observations;
- rewrite theories;
- replace N4 falsifiability analysis;
- replace N7 theory-population governance;
- replace N8 experiment strategy.

A later phase may connect N9 evidence return to automated scientific campaign orchestration.
