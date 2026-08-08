# PrimeAIExplorer Phase J6 — Pattern, Anomaly & Regime Discovery Engine

## Purpose

J6 moves PrimeAIExplorer from comparative measurement into structural
behavioral discovery.

J1-J5 answer:

- what study is being run,
- which model/condition cells exist,
- how models perform,
- how uncertain those comparisons are,
- which models lead on individual metrics,
- which models are Pareto-optimal.

J6 asks a deeper question:

> What stable structures, anomalous model behaviors, clusters, and regime
> transitions exist in the comparative evidence?

## Inputs

J6 consumes:

- J1 `ComparativeStudyDefinition`,
- J2 `ExperimentalMatrix`,
- raw `CellMetricObservation` evidence,
- J3 `ComparativeStatisticsReport`,
- J5 `BehavioralRankingReport`.

The J5 ranking report must reference the exact J3 statistics report supplied to
J6. This preserves the scientific provenance chain.

## Behavioral feature vectors

For every target, J6 extracts its mean value on every non-descriptive metric
from J3.

Each metric is standardized across targets:

    z = (value - metric_mean) / metric_population_std

Zero-variance features become zero.

This yields deterministic `BehavioralFeatureVector` objects with aligned metric
names.

## Behavioral distance

J6 uses Euclidean distance in standardized feature space.

Because metric dimensions are standardized first, large-unit metrics such as
latency do not automatically overwhelm bounded metrics such as accuracy.

## Clustering

J6 provides deterministic threshold-connected clustering:

1. connect two targets when their standardized Euclidean distance is less than
   or equal to the configured threshold;
2. compute connected components;
3. create a canonical cluster centroid;
4. assign a deterministic cluster identity.

This is intentionally simple and dependency-free. It establishes a stable J6
contract without claiming that one clustering algorithm is universally
scientifically optimal.

## Anomaly scoring

J6 computes each target's Euclidean distance from the global standardized
centroid.

Distances are then standardized across targets.

A target is flagged as anomalous when:

    anomaly_z_score >= configured threshold

The report preserves both the continuous score and the boolean flag.

## Regime discovery

When `primary_axis_id` is supplied, J6 detects transitions across one ordered
J1 study axis.

For every axis value, J6 builds a complete signature from:

- target identity,
- non-descriptive metric identity,
- mean observation value.

Each signature dimension is standardized across axis values.

The regime change score between adjacent axis values is the RMS distance
between their standardized signatures.

This provides a deterministic structural-change signal without claiming a
causal interpretation.

## Discovery policy

`DiscoveryPolicy` controls:

- cluster distance threshold,
- anomaly z threshold,
- regime-change threshold,
- optional primary ordered axis,
- metadata.

Policy identity is included in the J6 report SHA.

## Behavioral discovery report

`BehavioralDiscoveryReport` contains:

- study identity,
- matrix identity,
- J3 statistics-report identity,
- J5 ranking-report identity,
- discovery policy,
- standardized target feature vectors,
- behavioral clusters,
- anomaly records,
- optional regime transitions,
- deterministic SHA-256 identity.

Observation ordering does not change report identity.

## Scientific boundary

J6 discovers structural patterns.

It does not yet:

- state scientific hypotheses,
- assign explanatory mechanisms,
- claim causality,
- combine discoveries into evidence arguments,
- publish a final scientific narrative.

Those belong to J7 and J8.

## Phase J roadmap

    J1 Comparative Study Contracts
       ↓
    J2 Model Cohort & Experimental Matrix
       ↓
    J3 Cross-Model Comparative Statistics
       ↓
    J4 Statistical Significance & Uncertainty
       ↓
    J5 Behavioral Ranking & Pareto Analysis
       ↓
    J6 Pattern / Anomaly / Regime Discovery
       ↓
    J7 Scientific Hypothesis & Evidence Engine
       ↓
    J8 Comparative Science Observatory + Freeze
