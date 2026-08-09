# PrimeAIExplorer Phase L7 — Autonomous Research Cycle Orchestrator

## Purpose

L7 composes the frozen L1-L6 research-program components into one immutable,
auditable autonomous research cycle.

L7 does not duplicate the scientific logic owned by earlier phases.

It orchestrates:

- L5 evidence feedback,
- L4 autonomous scientific selection,
- L3 budget-aware scheduling,
- L6 immutable portfolio replanning.

Phase K remains the execution boundary that produces the evidence supplied to a
later L7 cycle.

## Cycle boundary

A cycle begins with:

- a frozen research program,
- its immutable L2 portfolio graph,
- the current L4 decision signals,
- evidence produced by previously executed campaign nodes.

L7 then performs:

    L5 evidence update
        ↓
    L4 scientific selection
        ↓
    L3 resource scheduling
        ↓
    executable = selected ∩ scheduled
        ↓
    L6 adaptive replanning
        ↓
    cycle identity + termination decision

## Why selected ∩ scheduled?

L4 answers which campaigns are scientifically desirable.

L3 independently answers which campaigns fit the current execution envelope.

L7 therefore defines executable work as the deterministic intersection of the
two immutable decisions.

This preserves the ownership of both L3 and L4 without teaching either phase
about the other's policy.

## Evidence timing

Evidence supplied to a cycle represents results already produced by the prior
Phase K execution boundary.

L5 incorporates that evidence before the next L4 selection, so completed
upstream work can unlock dependency-gated campaign intentions.

## Termination

L7 defines explicit termination states:

- `continue`
- `no_active_campaigns`
- `no_executable_campaigns`
- `max_cycles_reached`

Termination is therefore a recorded scientific-program decision rather than an
implicit loop condition.

## Cryptographic lineage

Each `ResearchCycleRecord` binds:

- previous cycle SHA,
- program SHA,
- portfolio SHA,
- L3 schedule SHA,
- L4 selection SHA,
- L5 feedback SHA,
- L6 revision SHA,
- selected nodes,
- scheduled nodes,
- executable nodes,
- completed nodes,
- termination state.

The record itself produces `cycle_sha256`.

`AutonomousResearchCycleResult` additionally binds the updated signal hashes,
active nodes, retired nodes, and L7 policy SHA into `result_sha256`.

## Multi-cycle lineage

The caller supplies the prior cycle's `cycle_sha256` as
`previous_cycle_sha256` to the next invocation.

Therefore:

    Cycle 0
       ↓ cycle_sha256
    Cycle 1.previous_cycle_sha256
       ↓
    Cycle 1
       ↓
    Cycle 2
       ...

This produces an immutable temporal chain of autonomous research decisions.

## Architectural principle

L7 orchestrates existing scientific contracts; it does not rewrite them.

Autonomous research is represented as a sequence of immutable, reproducible,
cryptographically linked scientific decisions.
