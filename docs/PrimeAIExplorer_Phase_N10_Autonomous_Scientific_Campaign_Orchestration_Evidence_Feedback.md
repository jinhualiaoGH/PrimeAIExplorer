# PrimeAIExplorer Phase N10 — Autonomous Scientific Campaign Orchestration & Evidence Feedback

## 1. Purpose

Phase N10 provides the higher-order control plane that coordinates multiple N8-selected
experiments, tracks their N9 execution/evidence return, evaluates campaign progress, and
routes returned evidence back into the scientific reasoning layers.

N10 closes the first governed scientific control loop in Phase N while preserving the
separation between operational completion and scientific truth.

## 2. Architectural position

N1 — Scientific Theory / Explanatory Model Contracts  
N2 — Cross-Discovery Knowledge Synthesis  
N3 — Automated Theory Formation  
N4 — Theory Competition / Consistency / Falsifiability  
N5 — Automated Theory Refinement / Evolution  
N6 — Autonomous Theory Lifecycle  
N7 — Scientific Theory Portfolio & Population Dynamics  
N8 — Autonomous Scientific Experiment Strategy & Discriminative Evidence Planning  
N9 — Governed Scientific Experiment Execution & Evidence Return  
**N10 — Autonomous Scientific Campaign Orchestration & Evidence Feedback**

## 3. Core responsibilities

N10 provides:

1. immutable campaign contracts;
2. dependency-aware multi-experiment orchestration;
3. deterministic readiness computation;
4. experiment dispatch identity tracking;
5. N9 evidence-return ingestion;
6. duplicate-evidence protection;
7. evidence feedback routing to N4/N5/N6/N7 responsibilities;
8. campaign-level budget and experiment-count governance;
9. campaign pause/resume/stop/cancel semantics;
10. governed stopping criteria;
11. campaign progress and resource metrics;
12. append-only provenance event chains;
13. deterministic campaign hashing;
14. campaign validation;
15. strict scientific-truth boundaries;
16. a public API validation contract.

## 4. Dependency semantics

Each campaign experiment may depend on zero or more other campaign experiments.

An experiment becomes `ready` only when all dependencies are terminal. Terminal experiment
states are:

- `evidence_returned`
- `skipped`
- `failed`

This permits deterministic wave-style campaign progression while preserving an explicit
record of why downstream experiments became eligible.

The campaign dependency graph must be acyclic.

## 5. Experiment states

N10 experiment states are:

- `pending`
- `ready`
- `dispatched`
- `evidence_returned`
- `skipped`
- `failed`

N10 does not execute the experiment itself. Dispatch establishes an immutable execution
identity that can be handled by N9.

## 6. Evidence feedback routing

Returned evidence may be routed to one of the existing scientific reasoning
responsibilities:

- `theory_competition` — N4
- `theory_refinement` — N5
- `theory_lifecycle` — N6
- `theory_portfolio` — N7

Routing records the evidence id, source experiment, evidence SHA-256, destination
responsibility, rationale, and a deterministic feedback SHA-256.

N10 routes evidence; it does not interpret the evidence as truth.

## 7. Campaign governance

Campaign policy may constrain:

- maximum total estimated campaign cost;
- maximum experiment count;
- minimum evidence-return count for automatic completion;
- whether all experiments must be terminal;
- whether pause/resume is allowed.

N10 never silently relaxes these controls.

## 8. Campaign stopping semantics

A campaign may complete automatically when configured stopping criteria are met.

A campaign may also be manually stopped or cancelled.

`completed` means that the campaign's operational stopping criteria were satisfied. It
does **not** mean that a scientific theory has been confirmed, proven, or established.

## 9. Scientific truth boundary

N10 is permitted to state operational facts such as:

- an experiment became ready;
- an experiment was dispatched;
- evidence was returned;
- evidence was routed;
- a campaign satisfied its stopping criteria.

N10 must not state:

- a theory is true;
- a theory is proven;
- a theory is scientifically confirmed;
- campaign completion establishes scientific truth;
- evidence routing itself falsifies or validates a theory.

Scientific interpretation remains the responsibility of the existing reasoning layers.

## 10. Closed-loop architecture

The N8–N10 loop is:

N8 experiment strategy  
→ N10 campaign orchestration  
→ N9 governed execution  
→ N9 evidence return  
→ N10 evidence ingestion/routing  
→ N4/N5/N6/N7 theory reasoning  
→ next N8 strategy

This is a governed control loop, not an unconstrained autonomous executor.

## 11. Provenance

Each campaign mutation appends an event containing:

- sequence;
- event kind;
- campaign identifier;
- detail;
- parent-event SHA-256;
- event SHA-256.

The complete campaign record receives a deterministic SHA-256 seal.

## 12. Frozen N10 six-path boundary

The intended N10 release boundary is exactly:

- `docs/PrimeAIExplorer_Phase_N10_Autonomous_Scientific_Campaign_Orchestration_Evidence_Feedback.md`
- `scientific_theory/__init__.py`
- `scientific_theory/campaign_orchestration_contracts.py`
- `scientific_theory/campaign_orchestration_engine.py`
- `scientific_theory/campaign_orchestration_validation.py`
- `tests/test_phase_n10_autonomous_scientific_campaign_orchestration_evidence_feedback.py`

The installer script is temporary and must be removed before freeze.

## 13. Non-goals

N10 does not:

- replace N8 experiment strategy;
- execute experiments directly;
- replace N9 execution governance;
- infer theory truth;
- rewrite theories;
- bypass N4/N5/N6/N7 scientific reasoning;
- call external laboratories, APIs, models, or hardware directly.

A later phase may add explicit cross-cycle research memory, campaign learning, or
meta-strategy across multiple completed campaigns.
