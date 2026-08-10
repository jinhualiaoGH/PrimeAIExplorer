# PrimeAIExplorer Phase N7 — Scientific Theory Portfolio & Population Dynamics

## 1. Purpose

Phase N7 extends the Phase N scientific-theory architecture from the lifecycle of an
individual theory to the governed dynamics of a population of theories.

N7 does **not** decide scientific truth. It provides immutable portfolio records,
deterministic selection semantics, population metrics, lineage preservation, policy
controls, and explicit scientific-truth boundaries.

## 2. Architectural position

N1 — Scientific Theory / Explanatory Model Contracts  
N2 — Cross-Discovery Knowledge Synthesis  
N3 — Automated Theory Formation  
N4 — Theory Competition / Consistency / Falsifiability  
N5 — Automated Theory Refinement / Evolution  
N6 — Autonomous Theory Lifecycle  
**N7 — Scientific Theory Portfolio & Population Dynamics**

## 3. Core responsibilities

N7 provides:

1. deterministic registration of theories into a portfolio;
2. evidence-score attachment without truth promotion;
3. portfolio-level selection pressure;
4. explicit active/challenged/dormant/superseded/rejected population states;
5. governed population floors and optional ceilings;
6. preservation of competing alternatives;
7. dormant-theory reactivation policy;
8. explicit rejected-theory reactivation governance;
9. predecessor/successor lineage linkage;
10. family-level population metrics;
11. append-only event provenance with SHA-256 chaining;
12. deterministic portfolio hashing;
13. portfolio validation;
14. a public API validation contract.

## 4. Scientific truth boundary

Portfolio membership, ranking, score, retention, activity, challenge state, dormancy,
supersession, or rejection are **workflow and evidentiary states**. None is a declaration
that a theory is true, proven, confirmed, or scientifically established.

The state vocabulary therefore deliberately excludes truth-valued terms.

## 5. Selection semantics

Selection is deterministic:

- candidates must be scored and non-terminal;
- ranking is descending by score;
- ties are broken by `theory_id`;
- retained theories become `active`;
- non-retained theories become `challenged` by default;
- policy may instead move non-retained theories to `dormant`;
- population floors and optional ceilings are enforced.

This preserves alternative hypotheses by default and avoids silently collapsing a
scientific portfolio to a single winner.

## 6. Lineage semantics

N7 supports explicit predecessor/successor links while requiring generation numbers to
increase across successor edges. A portfolio can therefore represent theory families and
revision lineages without overwriting historical theories.

## 7. Provenance

Every portfolio mutation appends an event containing:

- event sequence;
- event kind;
- affected theory identifier;
- human-readable reason/detail;
- parent event SHA-256;
- event SHA-256.

The portfolio itself receives a deterministic SHA-256 seal over member state and event
hashes.

## 8. Frozen N7 six-path boundary

The intended Phase N7 release boundary is:

- `docs/PrimeAIExplorer_Phase_N7_Scientific_Theory_Portfolio_Population_Dynamics.md`
- `scientific_theory/__init__.py`
- `scientific_theory/theory_population_contracts.py`
- `scientific_theory/theory_population_engine.py`
- `scientific_theory/theory_population_validation.py`
- `tests/test_phase_n7_scientific_theory_portfolio_population_dynamics.py`

The installer script is temporary and must be removed before freeze.

## 9. Non-goals

N7 does not:

- discover new evidence;
- perform N4 falsifiability analysis;
- perform N5 theory rewriting;
- replace the N6 lifecycle engine;
- schedule experiments;
- allocate compute resources;
- assert scientific truth.

A later phase may consume N7 portfolio structure to drive research-strategy or experiment
selection.
