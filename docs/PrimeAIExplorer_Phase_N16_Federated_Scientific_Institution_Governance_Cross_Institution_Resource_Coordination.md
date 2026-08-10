# PrimeAIExplorer Phase N16 - Federated Scientific Institution Governance & Cross-Institution Resource Coordination

## Purpose

Phase N16 moves PrimeAIExplorer above one institution's long-horizon scientific strategy
into governance of multiple scientific institutions.

N15 governs the strategy of one institution. N16 coordinates a federation of institutions
that may cooperate, compete for finite resources, or carry conflicting strategic
constraints.

N16 is a federation-governance layer. It does not establish scientific truth and does not
execute experiments, campaigns, programs, missions, institutions, external APIs,
laboratories, or hardware.

## Architectural position

N13 governs multi-program scientific missions.
N14 governs multiple missions within an institution.
N15 governs long-horizon strategy for one institution.
N16 governs multiple strategy-bearing institutions as a scientific federation.

Hierarchy:

Experiment
-> Campaign
-> Program
-> Mission
-> Institution
-> Institutional Strategy
-> Scientific Federation

## Core responsibilities

N16 provides:

1. immutable scientific-federation contracts;
2. institution-membership lifecycle states;
3. federation lifecycle states;
4. strategy-bearing institution references;
5. strategic-alignment scoring;
6. federation-diversity scoring;
7. evidence-maturity scoring;
8. coordination-value scoring;
9. resilience scoring;
10. cost-aware cross-institution allocation;
11. deterministic ranking and tie-breaking;
12. minimum/maximum active-institution constraints;
13. maximum total federation allocation;
14. explicit institution complementarity;
15. explicit institution conflict relations;
16. conflict-aware active-institution selection;
17. active-domain diversity metrics;
18. deterministic federation hashing;
19. append-only provenance event chains;
20. strict truth and non-execution boundaries.

## Federation score

score =
strategic_alignment_weight * strategic_alignment
+ federation_diversity_weight * diversity_value
+ evidence_maturity_weight * evidence_maturity
+ coordination_value_weight * coordination_value
+ resilience_weight * resilience_value
- cost_weight * estimated_allocation

This is a governance and resource-coordination score only.

## Institution membership states

- proposed
- active
- paused
- deferred
- retired

Retired institution memberships are terminal.

## Federation states

- planned
- active
- paused
- completed
- stopped
- cancelled

These are governance states, not truth states.

## Conflict and complementarity

N16 may record explicit complementary and conflicting institution relationships.
Conflicting institutions are not simultaneously selected into the active federation
portfolio by the default adaptation engine.

This is an operational constraint. It is not a statement that one institution, theory,
mission, or scientific result is correct.

## Truth boundary

High federation score is not scientific truth.
Institutional alignment is not scientific proof.
Evidence maturity is not confirmation of a theory.
Federation activation is not acceptance of scientific claims.

## Non-execution boundary

N16 coordinates institutions only. It does not directly execute lower-level science or
external actions.

## Intended N16 six-path release boundary

- docs/PrimeAIExplorer_Phase_N16_Federated_Scientific_Institution_Governance_Cross_Institution_Resource_Coordination.md
- scientific_theory/__init__.py
- scientific_theory/scientific_federation_contracts.py
- scientific_theory/scientific_federation_engine.py
- scientific_theory/scientific_federation_validation.py
- tests/test_phase_n16_federated_scientific_institution_governance_cross_institution_resource_coordination.py

The installer script is temporary and must be removed before freeze.
