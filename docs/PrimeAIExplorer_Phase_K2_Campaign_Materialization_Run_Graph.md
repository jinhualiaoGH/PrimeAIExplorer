# PrimeAIExplorer Phase K2 — Campaign Materialization & Run Graph

## Purpose

K2 converts the immutable K1 scientific campaign definition and campaign plan
into an exact, reproducible execution graph.

K2 remains execution-free. It describes what must be run, in what dependency
structure, in which execution waves, and through which Phase H runtime binding.

Provider calls begin in K3.

## Inputs

K2 consumes:

- `ScientificCampaignDefinition` from K1,
- `CampaignPlan` from K1.

The K2 materializer verifies that campaign ID and campaign SHA match the plan
before graph construction.

## Run nodes

Each `CampaignRunCell` becomes one `CampaignRunNode`.

A node records:

- deterministic node ID,
- K1 run ID,
- campaign SHA,
- input ID,
- target ID,
- ordinal,
- node kind,
- runtime binding.

Node identity is deterministic.

## Phase H runtime binding

Every execution node receives a `RuntimeBinding` whose bridge phase must be
`H`.

The binding records:

- runtime ID,
- bridge phase,
- handler name,
- provider ID,
- model ID.

K2 does not invoke Phase H. It creates the immutable binding contract that K3
will consume.

## Dependencies

When K1 `deterministic_order=True`, K2 materializes a hard dependency chain in
ordinal order.

When deterministic order is disabled, K2 creates no synthetic dependencies and
uses the configured concurrency to construct execution waves.

## Execution waves

`ExecutionWave` partitions graph nodes into reproducible scheduling groups.

For deterministic serial campaigns:

    wave 1 → node 1
    wave 2 → node 2
    ...

For parallel campaigns:

    nodes are ordered canonically
    then partitioned by concurrency

Every graph node must occur in exactly one wave.

## Graph validation

`CampaignRunGraph` rejects:

- duplicate node IDs,
- duplicate run IDs,
- dependencies referencing unknown nodes,
- missing wave coverage,
- nodes appearing in multiple waves,
- graph cycles.

## Materialization audit

`audit_materialization` verifies:

- campaign SHA,
- plan SHA,
- graph SHA,
- node count,
- run inventory,
- dependency count,
- wave count.

The audit itself has a deterministic SHA-256 identity.

## Determinism

K2 preserves K1 canonicalization.

Reordering logically identical campaign input or target bindings must not
change the K2 graph SHA.

## Scientific boundary

K2 materializes an execution graph.

It does not:

- invoke providers,
- retry failed calls,
- maintain execution state,
- checkpoint progress,
- persist results,
- adapt outputs into Phase J observations.

Those belong to K3-K5.

## Phase K roadmap

    K1 Scientific Campaign Orchestration Contracts
       ↓
    K2 Campaign Materialization & Run Graph
       ↓
    K3 Automated Execution Coordinator
       ↓
    K4 Durable Campaign State & Resume Bridge
       ↓
    K5 Observation Adapter into Phase J
       ↓
    K6 Automated Comparative Analysis Pipeline
       ↓
    K7 Campaign Observatory & Scientific Release
       ↓
    K8 Phase K Integration / Automation Architecture Freeze
