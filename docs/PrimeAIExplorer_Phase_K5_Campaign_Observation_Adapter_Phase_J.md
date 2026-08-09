# PrimeAIExplorer Phase K5 — Campaign Observation Adapter into Phase J

## Purpose

K5 is the canonical bridge from automated campaign execution into the frozen
Phase J comparative-science architecture.

K1-K4 conduct and preserve the experiment.

K5 translates validated execution evidence into Phase J
`CellMetricObservation` records without weakening provenance.

## Inputs

K5 consumes:

- K1 `ScientificCampaignDefinition`,
- K2 `CampaignRunGraph`,
- K4 `CampaignStateSnapshot`,
- J1 `ComparativeStudyDefinition`,
- J2 `ExperimentalMatrix`,
- metric values derived from validated successful execution results.

## Provenance boundary

Before adaptation, K5 verifies:

- K1 campaign study ID == J1 study ID,
- K1 campaign study SHA == J1 study SHA,
- J2 matrix study SHA == J1 study SHA,
- K2 graph campaign SHA == K1 campaign SHA,
- K4 state campaign SHA == K1 campaign SHA,
- K4 state graph SHA == K2 graph SHA.

Only validated successful K4 node outcomes may be adapted.

## Metric values

`ObservationMetricValue` is the K5 metric-evidence contract.

It records:

- metric ID,
- finite numeric value,
- canonical metadata,
- deterministic SHA.

Metric extraction itself remains outside K5. K5 assumes the caller has already
derived the intended scientific metric value from the execution artifact.

## Matrix cell binding

Each K2 node is matched to exactly one J2 experimental-matrix cell using:

    target_id + input_id

K5 rejects missing or ambiguous matches.

This deliberately keeps K5 strict. If future studies use multiple repetitions
for the same target/input pair, the K1/K2 campaign definition should be extended
to bind the J2 cell identity explicitly rather than relying on inference.

## Observation adaptation

For each validated node and metric value, K5 creates a canonical
`CellMetricObservation` containing:

- observation ID,
- J1 study identity,
- J2 matrix identity,
- J2 cell identity,
- target ID,
- metric ID,
- value,
- repetition,
- matrix coordinate.

## Adaptation provenance

Each observation also gets an `ObservationAdaptationRecord` binding it back to:

- K1 campaign SHA,
- K2 graph SHA,
- K4 state SHA,
- K2 node ID,
- K1/K2 run ID,
- target/input identity,
- J1 study SHA,
- J2 matrix/cell identity,
- metric/value,
- source execution-result SHA,
- coordinate.

This preserves the full chain:

    execution evidence
        ↓
    campaign state
        ↓
    K5 adaptation record
        ↓
    Phase J observation

## Determinism

K5 canonicalizes:

- node-map ordering,
- per-node metric ordering,
- final observation ordering.

Logically identical metric evidence produces the same `batch_sha256`
independent of caller ordering.

## Scientific boundary

K5 translates evidence.

It does not:

- compute scientific metrics from raw model output,
- run J3-J8 analysis,
- reinterpret failed/blocked/skipped runs,
- fabricate missing matrix cells,
- infer ambiguous repetitions.

Those responsibilities belong to upstream metric extraction or K6 automated
analysis.

## Phase K roadmap

    K1 Scientific Campaign Orchestration Contracts
       ↓
    K2 Campaign Materialization & Run Graph
       ↓
    K3 Automated Execution Coordinator
       ↓
    K4 Durable Campaign State & Resume Bridge
       ↓
    K5 Campaign Observation Adapter into Phase J
       ↓
    K6 Automated Comparative Analysis Pipeline
       ↓
    K7 Campaign Observatory & Scientific Release
       ↓
    K8 Phase K Integration / Automation Architecture Freeze
