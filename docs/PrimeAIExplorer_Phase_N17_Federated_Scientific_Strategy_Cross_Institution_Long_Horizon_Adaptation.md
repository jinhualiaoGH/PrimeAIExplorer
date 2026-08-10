# PrimeAIExplorer Phase N17 - Federated Scientific Strategy & Cross-Institution Long-Horizon Adaptation

## Purpose

Phase N17 moves PrimeAIExplorer from federation-level institution coordination into
long-horizon strategy for the scientific federation itself.

N16 governs which institutions should participate under finite shared capacity.
N17 governs how federation-wide scientific objectives should adapt over time using
cross-institution support, federation alignment, diversity, resilience, coordination,
and resource constraints.

N17 is a strategic governance layer. It does not establish scientific truth, fabricate
evidence, or directly execute lower-level scientific work.

## Architectural position

Experiment
-> Campaign
-> Program
-> Mission
-> Institution
-> Institutional Strategy
-> Scientific Federation
-> Federated Scientific Strategy

## Core responsibilities

N17 provides:

1. immutable federated-strategy contracts;
2. federated strategic-objective lifecycle states;
3. cross-institution evidence-support scoring;
4. federation-alignment scoring;
5. cross-institution diversity scoring;
6. resilience scoring;
7. coordination scoring;
8. cost-aware objective ranking;
9. minimum/maximum active-objective constraints;
10. maximum total federated strategic allocation;
11. deterministic ranking and tie-breaking;
12. multi-institution support thresholds for strategic change;
13. explicit adaptation proposals;
14. continue/rebalance/expand/contract/pause/retire adaptation kinds;
15. governed application of adaptation proposals;
16. strategy pause/resume/supersede/retire lifecycle;
17. deterministic proposal and strategy hashing;
18. append-only provenance event chains;
19. validation and public API contracts;
20. strict truth/evidence/non-execution boundaries.

## Federated strategy score

score =
evidence_weight * evidence_support
+ federation_alignment_weight * federation_alignment
+ cross_institution_diversity_weight * cross_institution_diversity
+ resilience_weight * resilience_value
+ coordination_weight * coordination_value
- cost_weight * estimated_allocation

This is a planning and governance score only.

## Cross-institution change governance

By default, a strategic change other than continue requires support from at least two
institutions.

This prevents one institution from silently redefining federation-wide strategy.

## Scientific truth boundary

Repeated institutional support is not scientific truth.
Federation alignment is not scientific proof.
Strategic activation is not acceptance of a theory.
Applying a federation adaptation does not mean experiments ran.

## Non-execution boundary

N17 does not directly execute experiments, campaigns, programs, missions, institutions,
external APIs, laboratories, model providers, or hardware.

## Intended N17 six-path release boundary

- docs/PrimeAIExplorer_Phase_N17_Federated_Scientific_Strategy_Cross_Institution_Long_Horizon_Adaptation.md
- scientific_theory/__init__.py
- scientific_theory/federated_strategy_contracts.py
- scientific_theory/federated_strategy_engine.py
- scientific_theory/federated_strategy_validation.py
- tests/test_phase_n17_federated_scientific_strategy_cross_institution_long_horizon_adaptation.py

The installer script is temporary and must be removed before freeze.
