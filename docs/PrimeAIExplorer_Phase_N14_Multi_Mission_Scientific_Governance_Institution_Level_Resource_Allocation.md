# PrimeAIExplorer Phase N14 — Multi-Mission Scientific Governance & Institution-Level Resource Allocation

## 1. Purpose

Phase N14 moves PrimeAIExplorer above individual scientific missions into institution-level
governance of multiple scientific missions.

N14 determines which missions should remain active, deferred, paused, or retired under
finite scientific capacity, resource budgets, strategic value, mission diversity,
institutional alignment, historical support, coordination value, and explicit mission
conflicts.

N14 is a mission-portfolio governance layer. It does not establish scientific truth and
does not execute missions.

## 2. Architectural position

N1 — Scientific Theory / Explanatory Model Contracts
N2 — Cross-Discovery Knowledge Synthesis
N3 — Automated Theory Formation
N4 — Theory Competition / Consistency / Falsifiability
N5 — Automated Theory Refinement / Evolution
N6 — Autonomous Theory Lifecycle
N7 — Scientific Theory Portfolio & Population Dynamics
N8 — Autonomous Scientific Experiment Strategy
N9 — Governed Scientific Experiment Execution & Evidence Return
N10 — Autonomous Scientific Campaign Orchestration & Evidence Feedback
N11 — Cross-Campaign Scientific Memory & Meta-Learning
N12 — Long-Horizon Scientific Program Planning & Research Priority Adaptation
N13 — Multi-Program Scientific Portfolio Governance & Mission-Level Planning
**N14 — Multi-Mission Scientific Governance & Institution-Level Resource Allocation**

## 3. Core responsibilities

N14 provides:

1. immutable scientific-institution contracts;
2. mission-portfolio entries;
3. strategic-value scoring;
4. mission-diversity scoring;
5. institutional-alignment scoring;
6. cross-mission coordination scoring;
7. historical memory-support scoring;
8. resource-allocation penalties;
9. explicit complementarity and mission-conflict relations;
10. deterministic portfolio ranking and tie-breaking;
11. conflict-aware active-mission selection;
12. minimum/maximum active-mission governance;
13. maximum total institutional allocation;
14. mission lifecycle governance;
15. institution lifecycle governance;
16. active-domain diversity metrics;
17. deterministic institution hashing;
18. append-only provenance event chains;
19. public API and record validation;
20. strict scientific-truth and non-execution boundaries.

## 4. Institutional portfolio score

For each non-retired mission:

`score =
    strategic_value_weight * strategic_value
  + mission_diversity_weight * diversity_value
  + institutional_alignment_weight * institutional_alignment
  + coordination_value_weight * coordination_value
  + memory_support_weight * memory_support
  - cost_weight * estimated_allocation`

This score is a planning and allocation metric only.

## 5. Mission portfolio states

Missions managed by N14 may be:

- `proposed`
- `active`
- `paused`
- `deferred`
- `retired`

Retired missions are terminal and excluded from normal portfolio adaptation.

## 6. Institution lifecycle states

A scientific institution may be:

- `planned`
- `active`
- `paused`
- `completed`
- `stopped`
- `cancelled`

These describe governance status only.

## 7. Cross-mission coordination and conflict

A mission may explicitly name:

- complementary missions;
- conflicting missions.

N14 validates both relation sets. The same mission cannot be simultaneously complementary
and conflicting, and active selection will not place conflicting missions in the same
active portfolio.

This is operational governance, not a claim that one mission is scientifically correct.

## 8. Institution-level resource governance

Policy may constrain:

- minimum active missions;
- maximum active missions;
- maximum total allocation;
- strategic-value weight;
- mission-diversity weight;
- institutional-alignment weight;
- coordination-value weight;
- memory-support weight;
- cost penalty weight.

If the active-mission floor cannot be satisfied, N14 rejects the adaptation instead of
silently weakening institutional policy.

## 9. Scientific truth boundary

N14 may state that a mission has high strategic value, diversity, alignment, memory
support, coordination value, or institutional priority.

N14 must not state:

- a theory is true;
- a mission is scientifically proven;
- institutional priority confirms scientific correctness;
- an active mission establishes accepted truth;
- institutional completion establishes scientific truth.

The central semantic rule is:

`institutional priority != scientific truth`

## 10. Non-execution boundary

N14 plans and governs mission portfolios. It does not execute experiments, campaigns,
programs, missions, external APIs, laboratories, hardware, or AI providers.

## 11. Higher-order hierarchy

Experiment
→ Campaign
→ Program
→ Program Portfolio
→ Scientific Mission
→ Mission Portfolio
→ Scientific Institution

The learning/control loop is:

N14 institutional mission portfolio
→ N13 mission planning
→ N12 long-horizon program priorities
→ N8 experiment strategy
→ N10 campaign orchestration
→ N9 governed execution/evidence return
→ N10 evidence feedback
→ N4/N5/N6/N7 theory reasoning
→ N11 memory/meta-learning
→ N12 program adaptation
→ N13 mission adaptation
→ N14 institution portfolio adaptation

## 12. Provenance

Each N14 mutation appends an event containing:

- sequence;
- event kind;
- subject id;
- detail;
- parent-event SHA-256;
- event SHA-256.

The complete institution record receives a deterministic SHA-256 seal.

## 13. Frozen N14 six-path boundary

The intended N14 release boundary is exactly:

- `docs/PrimeAIExplorer_Phase_N14_Multi_Mission_Scientific_Governance_Institution_Level_Resource_Allocation.md`
- `scientific_theory/__init__.py`
- `scientific_theory/scientific_institution_contracts.py`
- `scientific_theory/scientific_institution_engine.py`
- `scientific_theory/scientific_institution_validation.py`
- `tests/test_phase_n14_multi_mission_scientific_governance_institution_level_resource_allocation.py`

The installer script is temporary and must be removed before freeze.

## 14. Non-goals

N14 does not:

- replace N13 mission planning;
- replace N12 program prioritization;
- replace N10 campaign orchestration;
- replace N9 execution governance;
- infer scientific truth;
- directly execute missions;
- bypass N4–N7 theory governance.

A later phase may govern multiple institutions, federation-level scientific objectives,
or cross-institution scientific resource allocation.
