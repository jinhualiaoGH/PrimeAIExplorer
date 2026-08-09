# PrimeAIExplorer Phase L4 — Autonomous Campaign Selection & Decision Policy

## Purpose

L4 introduces auditable autonomous scientific prioritization above the frozen
L1-L3 research-program infrastructure.

L4 answers:

    Which currently eligible campaign intention should be attempted next?

L4 does not schedule resources. L3 remains responsible for deciding whether
selected work fits the current execution budget.

## Inputs

- `ResearchProgramDefinition`
- `CampaignPortfolioGraph`
- one `CampaignDecisionSignal` per portfolio node
- optional `CampaignSelectionPolicy`
- optional completed-node set

## Decision signals

Each campaign intention receives normalized scientific signals:

- expected information gain,
- uncertainty reduction,
- novelty value,
- evidence value,
- redundancy penalty.

These signals are immutable and hash-addressable.

## Objective priority

L4 derives a deterministic numeric value from L1 `ResearchPriority`:

- low = 0.25
- normal = 0.50
- high = 0.75
- critical = 1.00

## Deterministic scoring

The default score is:

    priority_weight * objective_priority
  + information_gain_weight * expected_information_gain
  + uncertainty_weight * uncertainty_reduction
  + novelty_weight * novelty_value
  + evidence_weight * evidence_value
  - redundancy_weight * redundancy_penalty

All weights belong to the immutable `CampaignSelectionPolicy`.

## Decisions

Every portfolio node receives exactly one decision:

- `selected`
- `rejected_threshold`
- `rejected_limit`
- `blocked_dependency`

No node disappears silently.

## Dependency semantics

L4 selects the next scientifically eligible work.

A node whose upstream dependency is not in the completed-node set is marked
`blocked_dependency`.

This differs intentionally from L3, where dependencies govern scheduling of
already selected work.

## Auditability

L4 stores:

- signal hashes,
- policy hash,
- per-node scores,
- rank,
- decision,
- reason,
- completed-node provenance,
- `selection_sha256`.

Autonomy therefore remains reproducible and scientifically inspectable.

## Architecture

    L1 Research Program & Objectives
       ↓
    L2 Immutable Campaign Portfolio
       ↓
    L4 Autonomous Scientific Selection
       ↓
    L3 Budget-Aware Scheduling
       ↓
    Phase K Campaign Execution

## Principle

Autonomy must not mean opacity.

PrimeAIExplorer may choose scientific work automatically, but every choice must
be reconstructable from explicit evidence signals, explicit policy weights,
frozen portfolio structure, and deterministic tie-breaking.
