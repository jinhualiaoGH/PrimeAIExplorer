# PrimeAIExplorer Phase N20 - Autonomous Scientific Discovery Loop Integration & Closed-Loop Scientific Orchestration

## Purpose

Phase N20 is an architectural integration milestone.

N1 through N19 introduced theory formation, theory competition, refinement, experiment
strategy, campaign orchestration, evidence feedback, meta-learning, program and mission
planning, institution strategy, federated governance, global research portfolio
coordination, and global scientific strategy.

N20 composes those capabilities into one governed scientific discovery loop.

It does not establish scientific truth. It does not fabricate evidence. It does not
directly execute experiments, model providers, laboratories, APIs, or hardware.

## Closed-loop architecture

Scientific Memory
-> Theory Formation
-> Theory Competition
-> Theory Refinement
-> Experiment Strategy
-> Campaign Orchestration
-> Evidence Feedback
-> Meta-Learning
-> Program / Mission Strategy
-> Federated / Global Strategy
-> Next Scientific Memory

The output of one validated cycle becomes the memory input of the next cycle.

## Core responsibilities

N20 provides:

1. immutable discovery-loop contracts;
2. explicit stage ordering;
3. stage artifact references and hashes;
4. stage validation flags;
5. evidence-bearing stage controls;
6. evidence-before-feedback safeguards;
7. loop decisions: advance/hold/revise/repeat/escalate/terminate;
8. deterministic decision hashes;
9. validation-before-close policy;
10. deterministic next-memory derivation;
11. cycle counters;
12. optional maximum-cycle limits;
13. pause/resume/complete/stop/cancel lifecycle;
14. append-only provenance event chains;
15. loop metrics;
16. public API validation;
17. strict truth boundary;
18. strict non-execution boundary;
19. no silent mutation of lower-level artifacts;
20. auditable closure from strategy back to scientific memory.

## Truth boundary

A closed loop is not scientific truth.
A validated stage is not a proven theory.
An ADVANCE decision is not confirmation.
A generated next-memory hash is provenance, not evidence.

## Non-execution boundary

N20 orchestrates references to scientific artifacts. It does not directly execute the
lower-level scientific systems represented by those artifacts.

## Intended N20 six-path release boundary

- docs/PrimeAIExplorer_Phase_N20_Autonomous_Scientific_Discovery_Loop_Integration_Closed_Loop_Scientific_Orchestration.md
- scientific_theory/__init__.py
- scientific_theory/discovery_loop_contracts.py
- scientific_theory/discovery_loop_engine.py
- scientific_theory/discovery_loop_validation.py
- tests/test_phase_n20_autonomous_scientific_discovery_loop_integration_closed_loop_orchestration.py

The installer script is temporary and must be removed before freeze.
