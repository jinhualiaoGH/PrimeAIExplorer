# PrimeAIExplorer Phase N8 — Autonomous Scientific Experiment Strategy & Discriminative Evidence Planning

## 1. Purpose

Phase N8 extends the Phase N architecture from managing a population of scientific
theories to planning which experiments should be performed next to discriminate among
those theories.

N8 is a **planning layer**. It does not execute experiments, ingest observations, or
declare scientific truth.

## 2. Architectural position

N1 — Scientific Theory / Explanatory Model Contracts  
N2 — Cross-Discovery Knowledge Synthesis  
N3 — Automated Theory Formation  
N4 — Theory Competition / Consistency / Falsifiability  
N5 — Automated Theory Refinement / Evolution  
N6 — Autonomous Theory Lifecycle  
N7 — Scientific Theory Portfolio & Population Dynamics  
**N8 — Autonomous Scientific Experiment Strategy & Discriminative Evidence Planning**

## 3. Core responsibilities

N8 provides:

1. immutable experiment-proposal contracts;
2. explicit theory-disagreement targets;
3. expected-information-gain assessment;
4. discrimination-score assessment;
5. experiment cost estimation;
6. deterministic utility calculation;
7. deterministic strategy ranking and tie-breaking;
8. maximum experiment-count constraints;
9. total-cost constraints;
10. minimum-selection governance;
11. selected/deferred/rejected planning states;
12. theory-coverage metrics;
13. append-only event provenance with SHA-256 chaining;
14. deterministic strategy hashing;
15. strategy validation;
16. a public API validation contract.

## 4. Discriminative experiment boundary

Every N8 experiment proposal must target at least two distinct theories. This encodes
the architectural purpose of the phase: select observations that can distinguish among
competing explanatory models rather than merely collect undirected data.

## 5. Utility semantics

For an assessed experiment:

`utility = information_weight * expected_information_gain
         + discrimination_weight * discrimination_score
         - cost_weight * estimated_cost`

Weights are supplied by `ExperimentStrategyPolicy`.

Ranking is deterministic:

1. higher utility first;
2. ties are broken lexicographically by `experiment_id`.

The utility function is a planning score only. It is not a probability of truth.

## 6. Resource governance

The selection policy may constrain:

- minimum number of selected experiments;
- maximum number of selected experiments;
- maximum total estimated cost;
- information/discrimination/cost weights.

If the minimum-selection requirement cannot be met under the supplied constraints, the
selection operation fails rather than silently weakening the policy.

## 7. Scientific truth boundary

N8 states are:

- `proposed`
- `eligible`
- `selected`
- `deferred`
- `rejected`

No state means that a theory is true, proven, confirmed, or scientifically established.

A high experiment utility also does not imply that any targeted theory is more likely to
be true.

## 8. Execution-neutral boundary

N8 deliberately does **not** contain states such as:

- `running`
- `executed`
- `completed`
- `succeeded`

`selected` means selected for an experimental plan only.

N8 does not:

- call laboratories, models, APIs, or external tools;
- schedule execution;
- claim an experiment was run;
- ingest experimental outcomes;
- update theory evidence after execution.

Those capabilities belong to a later phase.

## 9. Provenance

Every strategy mutation appends an event containing:

- event sequence;
- event kind;
- affected experiment identifier;
- human-readable detail;
- parent-event SHA-256;
- event SHA-256.

The strategy snapshot receives a deterministic SHA-256 seal over proposals and event
hashes.

## 10. Frozen N8 six-path boundary

The intended N8 release boundary is exactly:

- `docs/PrimeAIExplorer_Phase_N8_Autonomous_Scientific_Experiment_Strategy.md`
- `scientific_theory/__init__.py`
- `scientific_theory/experiment_strategy_contracts.py`
- `scientific_theory/experiment_strategy_engine.py`
- `scientific_theory/experiment_strategy_validation.py`
- `tests/test_phase_n8_autonomous_scientific_experiment_strategy.py`

The installer script is temporary and must be removed before freeze.

## 11. Non-goals

N8 does not:

- execute experiments;
- acquire new observations;
- perform N4 falsifiability analysis itself;
- rewrite theories;
- replace N6 lifecycle governance;
- replace N7 theory-population governance;
- assert scientific truth.

A later phase may consume the selected N8 experiment plan and govern execution,
observation capture, and closed-loop evidence return.
