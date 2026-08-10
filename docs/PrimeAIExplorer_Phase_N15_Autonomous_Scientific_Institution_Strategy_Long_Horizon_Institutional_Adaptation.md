# PrimeAIExplorer Phase N15 - Autonomous Scientific Institution Strategy & Long-Horizon Institutional Adaptation

## Purpose

Phase N15 moves PrimeAIExplorer from institution-level mission portfolio governance into long-horizon institutional scientific strategy.

N14 governs which scientific missions should be active under finite institutional capacity. N15 governs how the institution itself should adapt strategic objectives over time using accumulated mission-level evidence, institutional alignment, novelty, resilience, coordination value, and resource constraints.

N15 is a strategic governance layer. It does not establish scientific truth, fabricate evidence, or directly execute lower-level scientific work.

## Architectural position

N1 through N14 provide theory, experiment, campaign, memory, program, mission, and institution-level governance. N15 adds autonomous long-horizon institutional strategy and adaptation.

## Core responsibilities

N15 provides immutable strategy contracts, strategic-objective lifecycle states, evidence/alignment/novelty/resilience/coordination scoring, resource-aware ranking, active-objective floors and ceilings, multi-mission support thresholds for strategic change, explicit adaptation proposals, deterministic hashes, append-only provenance, metrics, validation, and strict truth/evidence/non-execution boundaries.

## Strategy semantics

Strategic objective states:
- proposed
- active
- deferred
- completed
- retired

Institutional strategy states:
- draft
- active
- adapting
- paused
- superseded
- retired

Adaptation kinds:
- continue
- rebalance
- expand
- contract
- pause
- retire

By default, a strategic change other than continue requires support from at least two missions.

## Strategic score

score =
evidence_weight * evidence_support
+ institutional_alignment_weight * institutional_alignment
+ novelty_weight * novelty_value
+ resilience_weight * resilience_value
+ coordination_weight * coordination_value
- cost_weight * estimated_allocation

This is a planning score only.

## Boundaries

Repeated mission support is not scientific truth.
Strategic priority is not scientific proof.
Applying an adaptation proposal does not mean experiments ran.
N15 does not mutate lower-level evidence or mission records silently.

## Intended N15 six-path release boundary

- docs/PrimeAIExplorer_Phase_N15_Autonomous_Scientific_Institution_Strategy_Long_Horizon_Institutional_Adaptation.md
- scientific_theory/__init__.py
- scientific_theory/institutional_strategy_contracts.py
- scientific_theory/institutional_strategy_engine.py
- scientific_theory/institutional_strategy_validation.py
- tests/test_phase_n15_autonomous_scientific_institution_strategy_long_horizon_institutional_adaptation.py

The installer is temporary and must be removed before freeze.
