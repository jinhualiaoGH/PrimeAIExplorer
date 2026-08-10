# PrimeAIExplorer Phase N18 - Multi-Federation Scientific Governance & Global Research Portfolio Coordination

## Purpose

Phase N18 moves PrimeAIExplorer above one federation's long-horizon scientific strategy
into governance of multiple scientific federations.

N17 governs strategy within a single federation. N18 coordinates multiple federations
under a shared global research portfolio, including finite resources, federation
complementarity, federation conflict, diversity, evidence maturity, coordination value,
and resilience.

N18 is a global research-governance layer. It does not establish scientific truth and
does not execute experiments, campaigns, programs, missions, institutions, federations,
external APIs, laboratories, model providers, or hardware.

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

## Core responsibilities

N18 provides:

1. immutable global research-portfolio contracts;
2. federation portfolio lifecycle states;
3. global portfolio lifecycle states;
4. strategy-bearing federation references;
5. global-alignment scoring;
6. federation-diversity scoring;
7. evidence-maturity scoring;
8. coordination-value scoring;
9. resilience scoring;
10. cost-aware global allocation;
11. deterministic ranking and tie-breaking;
12. minimum/maximum active-federation constraints;
13. maximum total global allocation;
14. explicit federation complementarity;
15. explicit federation conflict relations;
16. conflict-aware active-federation selection;
17. active-domain diversity metrics;
18. deterministic portfolio hashing;
19. append-only provenance event chains;
20. strict truth and non-execution boundaries.

## Global federation score

score =
global_alignment_weight * global_alignment
+ federation_diversity_weight * diversity_value
+ evidence_maturity_weight * evidence_maturity
+ coordination_value_weight * coordination_value
+ resilience_weight * resilience_value
- cost_weight * estimated_allocation

This is a governance and resource-coordination score only.

## Truth boundary

High global score is not scientific truth.
Federation priority is not scientific proof.
Evidence maturity is not confirmation of a theory.
Global portfolio activation is not acceptance of scientific claims.

## Non-execution boundary

N18 coordinates federations only. It does not directly execute lower-level science or
external actions.

## Intended N18 six-path release boundary

- docs/PrimeAIExplorer_Phase_N18_Multi_Federation_Scientific_Governance_Global_Research_Portfolio_Coordination.md
- scientific_theory/__init__.py
- scientific_theory/global_research_portfolio_contracts.py
- scientific_theory/global_research_portfolio_engine.py
- scientific_theory/global_research_portfolio_validation.py
- tests/test_phase_n18_multi_federation_scientific_governance_global_research_portfolio_coordination.py

The installer script is temporary and must be removed before freeze.
