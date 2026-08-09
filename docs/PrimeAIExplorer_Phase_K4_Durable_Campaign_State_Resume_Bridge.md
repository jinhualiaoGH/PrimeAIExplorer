# PrimeAIExplorer Phase K4 — Durable Campaign State & Resume Bridge

## Purpose

K4 makes K3 campaign progress restart-safe.

Its central scientific invariant is:

    validated successful work must survive interruption

K4 does not duplicate the Phase I storage subsystem. Instead, it defines a
small durable-state backend contract and a content-addressed bridge that can be
implemented by the existing Phase I artifact/checkpoint layer.

## Campaign state snapshot

`CampaignStateSnapshot` records:

- campaign ID,
- campaign SHA,
- graph SHA,
- state status,
- canonical node outcomes,
- successful-node inventory,
- deterministic state SHA.

A snapshot may be complete or partial.

## State statuses

K4 defines:

- `created`,
- `running`,
- `interrupted`,
- `complete`.

## Content-addressed checkpoint

`DurableCampaignStateBridge.save()` serializes campaign state into canonical
JSON bytes and writes them to:

    campaign_state/
        <campaign-sha>/
        <graph-sha>/
        <state-sha>.json

The resulting `CampaignCheckpoint` records:

- checkpoint ID,
- campaign SHA,
- graph SHA,
- state SHA,
- locator.

The checkpoint itself has a deterministic SHA.

## Backend contract

`CampaignStateBackend` requires only:

- `write_bytes(locator, data)`,
- `read_bytes(locator)`.

This deliberately avoids recreating Phase I persistence logic.

K4 ships an in-memory reference backend for tests. A production K4→I adapter
can map the same contract onto the Phase I durable artifact/checkpoint store.

## Checkpoint verification

Loading a checkpoint verifies:

- canonical JSON schema,
- embedded state SHA,
- checkpoint campaign SHA,
- checkpoint graph SHA,
- checkpoint state SHA.

Tampered bytes or mismatched provenance are rejected.

## Resume planning

`CampaignResumePlanner` compares:

- K1 campaign identity,
- K2 graph identity,
- K4 checkpoint state.

Validated successful nodes become:

    protected_success_node_ids

and are explicitly excluded from:

    resume_node_ids

All graph nodes not already validated successful are eligible for resumed
execution.

This includes interrupted, failed, blocked, skipped, or not-yet-observed nodes.

## Successful-work protection

K4 freezes a strong rule:

    success once validated
        must not be re-executed by resume planning

`ResumePlan` rejects overlap between protected successful nodes and resumed
nodes.

`merge_resumed_outcomes()` also rejects any attempt to replace an already
validated successful outcome.

## Restart equivalence

K4 explicitly tests:

    continuous execution state
        ==
    partial checkpoint + resumed outcomes

at the final `state_sha256` identity boundary.

This is the core restart-safety property of Phase K.

## Scientific boundary

K4 owns durable campaign state contracts and resume planning.

It does not:

- invoke providers,
- execute resumed nodes,
- own the Phase I storage implementation,
- transform results into Phase J observations.

K5 will bridge K3/K4 execution evidence into Phase J observation structures.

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
