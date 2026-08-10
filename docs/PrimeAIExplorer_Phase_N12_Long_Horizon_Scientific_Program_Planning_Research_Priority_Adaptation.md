# PrimeAIExplorer Phase N12 — Long-Horizon Scientific Program Planning & Research Priority Adaptation

Phase N12 moves PrimeAIExplorer above individual campaigns and cross-campaign memory into
long-horizon scientific program governance. It converts truth-neutral N11 memory and
meta-learning signals into governed research priorities that shape future N8 strategy
and N10 campaign orchestration.

## Architectural position

N1 Theory Contracts → N2 Knowledge Synthesis → N3 Theory Formation → N4 Competition →
N5 Refinement → N6 Lifecycle → N7 Theory Population → N8 Experiment Strategy →
N9 Execution/Evidence Return → N10 Campaign Orchestration → N11 Cross-Campaign Memory →
**N12 Long-Horizon Scientific Program Planning & Research Priority Adaptation**

## Core responsibilities

N12 provides immutable scientific-program contracts, research-priority lifecycle states,
memory/novelty/strategic-value scoring, resource-allocation penalties, deterministic
priority ranking, active-priority floors and ceilings, allocation governance,
pause/resume/complete/stop/cancel semantics, retired-priority governance, N11
tag/route preference carriage, provenance chains, deterministic hashing, metrics,
validation, and strict scientific-truth boundaries.

## Priority score

`score = memory_weight*memory_support + novelty_weight*novelty_score
       + strategic_value_weight*strategic_value - cost_weight*estimated_allocation`

This is a planning score, not a probability of scientific truth.

## States

Research priorities: `proposed`, `active`, `deferred`, `retired`.

Scientific programs: `planned`, `active`, `paused`, `completed`, `stopped`, `cancelled`.

Retired priorities are terminal. Preferred and avoid tags must remain disjoint.

## Scientific truth boundary

High memory support, novelty, strategic value, active priority status, or program
completion do not establish that any theory is true, proven, confirmed, or scientifically
accepted.

## Higher-order loop

N12 priorities → N8 strategy → N10 campaign → N9 execution/evidence → N10 feedback →
N4/N5/N6/N7 reasoning → N11 memory/meta-learning → N12 adaptation → next cycle.

## Frozen N12 six-path boundary

- `docs/PrimeAIExplorer_Phase_N12_Long_Horizon_Scientific_Program_Planning_Research_Priority_Adaptation.md`
- `scientific_theory/__init__.py`
- `scientific_theory/scientific_program_contracts.py`
- `scientific_theory/scientific_program_engine.py`
- `scientific_theory/scientific_program_validation.py`
- `tests/test_phase_n12_long_horizon_scientific_program_planning_research_priority_adaptation.py`

The installer is temporary and must be removed before freeze.
