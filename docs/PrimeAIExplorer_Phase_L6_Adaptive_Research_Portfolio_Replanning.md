# PrimeAIExplorer Phase L6 — Adaptive Research Portfolio Replanning

## Purpose

L6 converts the L5 evidence-feedback state and the next L4 selection state into
an immutable revision of the remaining research portfolio.

L6 does not mutate the original L2 portfolio graph.

Instead, it creates a new revision identity that records which portfolio nodes
remain active and which are retired from the next research cycle.

## Inputs

- `ResearchProgramDefinition`
- source `CampaignPortfolioGraph`
- L5 `EvidenceFeedbackResult`
- L4 `CampaignSelectionResult`
- optional `PortfolioReplanningPolicy`

## Replanning decisions

Every source portfolio node receives one decision:

- `keep`
- `complete`
- `retire_low_value`
- `blocked_dependency`

Completed nodes can be retired from the remaining portfolio while preserving
their provenance.

Nodes whose updated scientific score falls below the replanning threshold can
also be retired.

Dependency-blocked nodes remain explicit and active unless another policy rule
retires them.

## Immutable lineage

Each `AdaptivePortfolioRevision` binds:

- L1 program SHA,
- source L2 portfolio SHA,
- L5 feedback SHA,
- L4 selection SHA,
- L6 policy SHA,
- completed nodes,
- active nodes,
- retired nodes,
- per-node replanning records,
- deterministic `revision_sha256`.

The original portfolio remains unchanged.

## Architectural loop

    L1 Research Program
       ↓
    L2 Source Portfolio
       ↓
    L4 Selection
       ↓
    L3 Scheduling
       ↓
    Phase K Execution
       ↓
    L5 Evidence Feedback
       ↓
    L4 Updated Selection
       ↓
    L6 Adaptive Portfolio Revision
       ↓
    next research cycle

## Principle

Adaptive research should revise future work without rewriting history.

PrimeAIExplorer therefore treats replanning as a new immutable scientific
artifact rather than an in-place mutation of the original portfolio.
