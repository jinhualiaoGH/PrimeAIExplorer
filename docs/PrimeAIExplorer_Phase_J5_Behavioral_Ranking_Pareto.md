# PrimeAIExplorer Phase J5 — Behavioral Ranking & Pareto Analysis Engine

## Purpose

J5 converts J3 descriptive comparisons and J4 inferential evidence into
metric-aware rankings and multi-objective dominance analysis.

The core design principle is:

> PrimeAIExplorer must not hide scientific trade-offs behind an arbitrary
> single global score.

J5 therefore provides per-metric rankings, Pareto fronts, dominance
relationships, and model ranking profiles.

## Ranking policy

`RankingPolicy` defines:

- ranking method,
- significance alpha,
- whether adjusted significance is required,
- numeric tie tolerance,
- metadata.

J5 supports:

- `metric_value`
- `significance_aware`

The current J5 contract requires an inference report when
`significance_aware` is requested. This preserves the provenance boundary for
future significance-aware ordering rules.

## Metric ranking

For each non-descriptive metric J5 produces a deterministic `MetricRanking`.

Direction semantics come from J1:

- higher is better,
- lower is better,
- descriptive metrics are not ranked.

Rank ties are supported through a numeric tolerance.

## Pareto dominance

A target dominates another target when it is:

- no worse on every ranked metric, and
- strictly better on at least one ranked metric.

Descriptive metrics are ignored by Pareto dominance.

The resulting `ParetoFront` contains all non-dominated targets plus the full
dominance relation inventory.

## Model ranking profile

Each model profile records:

- target ID,
- per-metric ranks,
- Pareto-optimal status,
- targets it dominates,
- targets that dominate it.

This makes model trade-offs explicit rather than hiding them in one score.

## Determinism

J5 normalizes rankings, profiles, and dominance relations.

Reordering the J3 summary inputs must not change the J5 report identity.

This permutation-invariance contract is tested directly.

## Behavioral ranking report

`BehavioralRankingReport` contains:

- study identity,
- J3 statistics-report identity,
- optional J4 inference-report identity,
- ranking policy,
- per-metric rankings,
- Pareto front,
- model profiles,
- deterministic report SHA-256.

## Scientific boundary

J5 ranks and analyzes trade-offs.

It does not yet:

- detect temporal regimes,
- identify anomalies,
- cluster behavioral patterns,
- discover structural transitions,
- generate scientific hypotheses.

Those belong to J6 and J7.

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
    J7 Scientific Hypothesis & Evidence
       ↓
    J8 Comparative Science Observatory + Freeze
