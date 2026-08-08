# PrimeAIExplorer Phase J3 — Cross-Model Comparative Statistics Engine

## Purpose

J3 consumes completed metric observations attached to immutable J2 cells and
produces deterministic descriptive cross-model statistics.

J3 does not call AI providers, alter the J1 study design, or rebuild the J2
matrix.

The transformation is:

    J1 ComparativeStudyDefinition
               +
    J2 ExperimentalMatrix
               +
    completed cell metric observations
               ↓
    J3 ComparativeStatisticsReport

## Observation contract

`CellMetricObservation` binds one numeric metric value to:

- study identity,
- matrix identity,
- cell identity,
- target identity,
- metric identity,
- repetition,
- matrix coordinate,
- metadata.

J3 validates each observation against the J2 matrix before analysis.

Rejected cases include:

- unknown cells,
- wrong target for a cell,
- wrong repetition,
- wrong coordinate,
- undeclared metrics,
- duplicate observation IDs,
- duplicate metric observations for one cell.

## Descriptive statistics

For each target/metric combination J3 computes:

- count,
- mean,
- median,
- minimum,
- maximum,
- population variance,
- population standard deviation.

These statistics are deterministic and carry SHA-256 identity.

## Pairwise comparisons

J3 follows the comparison topology materialized by J2.

For each comparison pair and metric, J3 records:

- left mean,
- right mean,
- absolute difference,
- relative difference when defined,
- metric direction,
- win/tie/loss/descriptive outcome.

Metric direction semantics are preserved from J1:

- `higher_is_better`
- `lower_is_better`
- `descriptive`

A configurable tie tolerance is supported.

## Report identity

`ComparativeStatisticsReport` contains:

- study identity,
- matrix identity,
- observation count,
- target metric summaries,
- pairwise metric comparisons,
- deterministic report SHA-256.

Logically identical observation sets produce the same report identity even when
observation order changes.

## Scientific boundary

J3 is descriptive comparative science.

It intentionally does not perform:

- confidence intervals,
- bootstrap uncertainty,
- standard errors,
- hypothesis testing,
- p-values,
- multiple-comparison correction,
- effect-size inference,
- Bayesian posterior inference.

Those belong to J4.

## Phase J roadmap

    J1 Comparative Study Contracts
       ↓
    J2 Model Cohort & Experimental Matrix Engine
       ↓
    J3 Cross-Model Comparative Statistics Engine
       ↓
    J4 Statistical Significance & Uncertainty Engine
       ↓
    J5 Behavioral Ranking & Pareto Analysis
       ↓
    J6 Pattern / Anomaly / Regime Discovery
       ↓
    J7 Scientific Hypothesis & Evidence Engine
       ↓
    J8 Comparative Science Observatory + Freeze
