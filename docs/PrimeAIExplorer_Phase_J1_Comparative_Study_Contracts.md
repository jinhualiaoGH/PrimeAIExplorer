# PrimeAIExplorer Phase J1 — Comparative Study Contracts

## Purpose

Phase J moves PrimeAIExplorer above the frozen Phase I scientific
infrastructure and into comparative AI science.

J1 defines the immutable logical contracts for a comparative study without yet
expanding those contracts into an execution matrix.

The J1 scientific object answers:

> Which model targets are being compared, on which controlled inputs, across
> which experimental factors, using which metrics, replication policy, and
> comparison policy?

## Additive architecture

Phase I is frozen at v4.0. J1 therefore introduces a new top-level package:

    comparative_science/

It does not modify the frozen `campaign_repository` architecture.

## Core contracts

### ModelTargetRef

Identifies one model target by:

- target ID,
- provider,
- model,
- optional label,
- metadata.

The target ID is the stable identity used by later comparative stages.

### StudyInputRef

References controlled scientific inputs such as:

- dataset versions,
- prompt-suite versions,
- evaluation contracts,
- benchmark definitions.

J1 records identity and role; it does not materialize the input.

### StudyAxis

Describes one controlled experimental factor and its admissible values.

Examples:

- observation window,
- temperature,
- prompt strategy,
- dataset scale,
- representation family,
- seed policy.

Axis expansion belongs to J2.

### StudyMetricSpec

Declares one comparative outcome measure and its interpretation:

- higher is better,
- lower is better,
- descriptive.

Examples:

- accuracy,
- semantic correctness,
- latency,
- calibration error,
- fingerprint distance,
- drift magnitude.

### ReplicationPolicy

Declares:

- repetitions,
- minimum successful repetitions.

This makes repeated observation an explicit scientific contract.

### ComparisonPolicy

Declares which comparative relationships are intended:

- all pairs,
- baseline-vs-all,
- explicit custom pairs.

Actual statistical comparison belongs to later J phases.

### ComparativeStudyDefinition

The top-level immutable study definition contains:

- study ID,
- title,
- task family,
- model targets,
- input references,
- metrics,
- study axes,
- replication policy,
- comparison policy,
- metadata,
- deterministic SHA-256 identity.

Ordering of targets, metrics, axes, and inputs is normalized so logically
equivalent study definitions have identical study identity.

## Registry

`ComparativeStudyRegistry` provides:

- registration,
- idempotent duplicate registration,
- conflicting-ID rejection,
- deterministic listing,
- batch registration.

The registry is intentionally in-memory in J1. Durable persistence can reuse
the frozen Phase I infrastructure later without coupling J1 contracts to
storage.

## Scientific boundary

J1 defines the study.

It does **not** yet:

- enumerate model cohorts,
- expand study axes,
- generate execution cells,
- run providers,
- compute cross-model statistics,
- estimate significance,
- rank models,
- discover anomalies,
- generate hypotheses.

Those are later Phase J capabilities.

## Proposed Phase J roadmap

    J1 Comparative Study Contracts
       ↓
    J2 Model Cohort & Experimental Matrix Engine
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

## Design principle

Phase J should preserve the scientific guarantees established by G-I:

> comparative conclusions must remain traceable to controlled inputs,
> repeated observations, model/provider identity, evaluation contracts,
> durable evidence, and reproducible releases.
