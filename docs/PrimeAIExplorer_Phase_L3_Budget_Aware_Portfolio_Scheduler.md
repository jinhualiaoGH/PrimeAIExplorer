# PrimeAIExplorer Phase L3 — Budget-Aware Portfolio Scheduler

## Purpose

L3 consumes the immutable L2 `CampaignPortfolioGraph` and produces a
deterministic execution schedule under the L1 `ResourceEnvelope`.

L3 may choose which currently eligible campaign intentions are scheduled.

L3 may not alter:

- L1 research objectives,
- L2 objective/template bindings,
- L2 campaign nodes,
- L2 dependency edges,
- L2 portfolio identity.

## Inputs

- `ResearchProgramDefinition`
- `CampaignPortfolioGraph`
- optional `CampaignCostEstimate` values

## Budget dimensions

L3 enforces:

- total run budget,
- maximum parallel campaigns,
- optional cost-unit budget,
- optional wall-clock budget.

## Schedule decisions

Every L2 portfolio node appears exactly once in the schedule with one decision:

- `scheduled`
- `deferred_budget`
- `deferred_concurrency`
- `blocked_dependency`

No portfolio node silently disappears.

## Dependency semantics

A downstream node may be scheduled only when all of its upstream nodes are
also scheduled.

If an upstream node is deferred, the dependent node becomes
`blocked_dependency`.

## Concurrency semantics

`max_parallel_campaigns` is applied within each L2 topological execution wave.

This preserves the immutable dependency DAG while allowing controlled
parallelism among simultaneously eligible campaign intentions.

## Determinism

Scientifically equivalent inputs produce the same `schedule_sha256`.

Cost-estimate input order is irrelevant.

Human-facing `schedule_id` is deliberately excluded from schedule identity.

## Phase L architecture

    L1 Research Program & Objective Contracts
       ↓
    L2 Campaign Portfolio Materialization & Dependency Graph
       ↓
    L3 Budget-Aware Portfolio Scheduler
       ↓
    L4 Autonomous Campaign Selection & Decision Policy
       ↓
    L5 Longitudinal Research Ledger & Program Memory
       ↓
    L6 Evidence Feedback & Next-Experiment Planning
       ↓
    L7 Research Program Synthesis & Publication
       ↓
    L8 Phase L Integration & Architecture Freeze

## Design principle

    L2 defines what scientific campaign intentions exist.
    L3 decides which eligible intentions fit the current resource envelope.

Scheduling is therefore a resource-governance operation, not a scientific
redefinition operation.
