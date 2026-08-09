# PrimeAIExplorer Phase K3 — Automated Execution Coordinator

## Purpose

K3 executes the immutable campaign graph produced by K2 while preserving the
scientific determinism established in K1-K2.

K3 is an orchestration layer. It does not replace the Phase H provider/runtime
machinery and does not own durable checkpoint/resume state.

## Inputs

K3 consumes:

- K1 `ScientificCampaignDefinition`,
- K2 `CampaignRunGraph`,
- a `CampaignWaveDispatcher` implementation.

The dispatcher is the bridge into the existing Phase H execution subsystem.

## Execution request

Every K2 execution node is converted into an `ExecutionRequest` containing:

- node ID,
- run ID,
- campaign SHA,
- input ID,
- target ID,
- provider ID,
- model ID,
- Phase H runtime ID,
- handler,
- attempt number.

This preserves the K2 runtime binding all the way to dispatch.

## Wave dispatcher contract

`CampaignWaveDispatcher.dispatch_wave()` receives one logical execution wave
and returns one `DispatchResult` for every request.

Physical completion order is explicitly not part of scientific identity.

A dispatcher may return:

    B, A

even when the canonical node order is:

    A, B

K3 validates and canonicalizes the results before building the scientific
execution report.

## Retry and failure policy

K3 applies the K1 policy:

### RETRY

Failed nodes are retried up to:

    1 + max_retries_per_run

Only pending failed nodes are retried.

### CONTINUE

A failed node terminates after one attempt. Independent downstream work may
continue while dependency-blocked nodes are marked `blocked`.

### FAIL_FAST

After a terminal failure, later waves are marked `skipped`.

### Failure budget

When terminal failures exceed `max_failures`, later waves are skipped.

## Dependency semantics

Before dispatch, K3 verifies that all graph predecessors have terminal
outcomes.

If a predecessor did not succeed, the dependent node is marked:

    blocked

with an explicit `blocked_by` inventory.

If the graph wave ordering attempts to run a node before a predecessor has a
terminal outcome, K3 rejects the execution as invalid.

## Immutable node outcomes

`NodeExecutionOutcome` records:

- node/run identity,
- graph ordinal,
- execution wave,
- terminal status,
- complete attempt history,
- terminal result SHA when successful,
- blocking predecessors,
- failure/skip reason.

Possible terminal statuses:

- succeeded,
- failed,
- blocked,
- skipped.

## Campaign execution report

`CampaignExecutionReport` records:

- campaign identity,
- graph SHA,
- canonical node outcomes,
- success/failure/blocked/skipped counts,
- deterministic report SHA.

A report is `complete` only when every node succeeded.

## Deterministic orchestration

K3 freezes an important architecture rule:

    physical completion order
        !=
    scientific result order

The dispatcher may return wave results in arbitrary completion order. K3
reconstructs the canonical graph order before report identity is computed.

Thus two executions with identical result evidence but different physical
completion order produce the same K3 report SHA.

## Phase boundary

K3 coordinates execution but intentionally does not own:

- durable execution state,
- process restart,
- checkpoint persistence,
- resume planning,
- result catalog persistence,
- conversion to Phase J observations.

Those remain K4-K5 responsibilities.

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
