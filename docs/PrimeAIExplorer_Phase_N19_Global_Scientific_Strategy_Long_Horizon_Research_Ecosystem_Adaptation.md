# PrimeAIExplorer Phase N19 - Global Scientific Strategy & Long-Horizon Research Ecosystem Adaptation

## Purpose

Phase N19 moves PrimeAIExplorer from global research-portfolio coordination into
long-horizon strategy for the research ecosystem itself.

N18 governs which scientific federations should participate under finite global
capacity. N19 governs how global scientific objectives should adapt over time using
cross-federation evidence support, global alignment, ecosystem diversity, resilience,
coordination value, learning value, and resource constraints.

N19 is a strategic governance layer. It does not establish scientific truth, fabricate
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
-> Global Research Portfolio
-> Global Scientific Strategy

## Core responsibilities

N19 provides:

1. immutable global-strategy contracts;
2. ecosystem strategic-objective lifecycle states;
3. cross-federation evidence-support scoring;
4. global-alignment scoring;
5. ecosystem-diversity scoring;
6. resilience scoring;
7. coordination scoring;
8. learning-value scoring;
9. cost-aware objective ranking;
10. minimum/maximum active-objective constraints;
11. maximum total global strategic allocation;
12. deterministic ranking and tie-breaking;
13. multi-federation support thresholds for strategic change;
14. explicit adaptation proposals;
15. continue/rebalance/expand/contract/diversify/consolidate/pause/retire kinds;
16. governed application of adaptation proposals;
17. strategy pause/resume/supersede/retire lifecycle;
18. deterministic proposal and strategy hashing;
19. append-only provenance event chains;
20. strict truth/evidence/non-execution boundaries.

## Global ecosystem strategy score

score =
evidence_weight * evidence_support
+ global_alignment_weight * global_alignment
+ ecosystem_diversity_weight * ecosystem_diversity
+ resilience_weight * resilience_value
+ coordination_weight * coordination_value
+ learning_value_weight * learning_value
- cost_weight * estimated_allocation

This is a planning and governance score only.

## Strategic change governance

By default, a strategic change other than continue requires support from at least two
federations.

This prevents one federation from silently redefining global scientific strategy.

## Truth boundary

Repeated federation support is not scientific truth.
Global alignment is not scientific proof.
Learning value is not confirmation of a theory.
Strategic activation is not acceptance of scientific claims.

## Non-execution boundary

N19 does not directly execute experiments, campaigns, programs, missions, institutions,
federations, external APIs, laboratories, model providers, or hardware.

## Intended N19 six-path release boundary

- docs/PrimeAIExplorer_Phase_N19_Global_Scientific_Strategy_Long_Horizon_Research_Ecosystem_Adaptation.md
- scientific_theory/__init__.py
- scientific_theory/global_scientific_strategy_contracts.py
- scientific_theory/global_scientific_strategy_engine.py
- scientific_theory/global_scientific_strategy_validation.py
- tests/test_phase_n19_global_scientific_strategy_long_horizon_research_ecosystem_adaptation.py

The installer script is temporary and must be removed before freeze.
