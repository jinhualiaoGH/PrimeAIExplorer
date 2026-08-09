# PrimeAIExplorer Phase L8 — Research Program Integration & Architecture Freeze

## Purpose

L8 freezes PrimeAIExplorer Phase L as one coherent autonomous research-program
architecture.

L8 adds minimal runtime logic. Its primary responsibilities are:

- cross-phase integration verification,
- multi-cycle lineage validation,
- deterministic architecture snapshots,
- public API freeze,
- immutable Phase L completion evidence.

## Frozen Phase L architecture

    L1 Research Program & Objective Contracts
       ↓
    L2 Campaign Portfolio Materialization & Dependency Graph
       ↓
    L4 Autonomous Campaign Selection & Decision Policy
       ↓
    L3 Budget-Aware Portfolio Scheduler
       ↓
    Phase K Scientific Campaign Execution / Observation / Analysis
       ↓
    L5 Evidence Feedback & Signal Update
       ↓
    L6 Adaptive Research Portfolio Replanning
       ↓
    L7 Autonomous Research Cycle Orchestrator
       ↓
    L8 Research Program Integration & Architecture Freeze

The L4/L3 ordering is intentional at the research-control level:
scientific selection determines desirable work and L3 determines which selected
work is operationally schedulable.

## L8 integration invariants

L8 verifies that:

1. the L1 program identity remains stable;
2. the L2 portfolio identity remains stable;
3. L3 cannot create executable work outside the portfolio;
4. L4 selection remains bound to program and portfolio;
5. L5 evidence is restricted to valid portfolio nodes;
6. L6 revisions preserve source-portfolio lineage;
7. L7 cycle records preserve all L3-L6 SHA identities;
8. multi-cycle `previous_cycle_sha256` lineage is exact;
9. equivalent scientific inputs reproduce identical architecture snapshots;
10. Phase L public API exports the complete L1-L8 architecture boundary.

## Two-cycle integration proof

The principal L8 integration test executes two linked autonomous research
cycles.

    Cycle 0
       evidence A
          ↓
       L5 feedback A
          ↓
       L4 selection A
          ↓
       L3 scheduling A
          ↓
       L6 revision A
          ↓
       cycle_sha256 A
          │
          ▼
    Cycle 1.previous_cycle_sha256 = A
       evidence B
          ↓
       L5 feedback B
          ↓
       L4 selection B
          ↓
       L3 scheduling B
          ↓
       L6 revision B
          ↓
       cycle_sha256 B

This proves temporal research lineage rather than merely independent module
determinism.

## Architecture snapshot

`ResearchProgramArchitectureSnapshot` binds:

- L1 program SHA,
- source L2 portfolio SHA,
- ordered cycle SHA chain,
- ordered cycle-result SHA chain,
- final active portfolio nodes,
- final retired portfolio nodes.

Its `snapshot_sha256` is the final Phase L scientific-architecture identity.

## Public API freeze

L8 requires the package public API to include the major L1-L8 contracts and
engines.

This prevents Phase L completion from depending on internal, unexported module
paths.

## Release sequence

Phase L8 release:

    phase-l8-research-program-integration-freeze
    v7.0.0-phase-l8

Phase L completion release:

    phase-l-complete
    v7.0.0-phase-l-complete

## Architectural principle

An autonomous research system is scientifically trustworthy only when its
program intent, portfolio structure, decisions, resource constraints, evidence
updates, replanning operations, and temporal cycle lineage remain explicit and
reproducible.

Phase L freezes that complete chain as an immutable architecture.
