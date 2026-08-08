# PrimeAIExplorer Phase J4 — Statistical Significance & Uncertainty Engine

## Purpose

J4 is the first inferential layer in PrimeAIExplorer Phase J.

J3 produces descriptive cross-model statistics. J4 adds uncertainty
quantification and inferential evidence while preserving the complete
J1→J2→J3 provenance chain.

The transformation is:

    J1 study design
       ↓
    J2 immutable matrix
       ↓
    J3 metric observations / descriptive summaries
       ↓
    J4 uncertainty + effect size + hypothesis evidence

## Bootstrap uncertainty

J4 implements deterministic percentile bootstrap estimation for target-level
metric means.

Each bootstrap summary contains:

- sample count,
- resample count,
- point estimate,
- bootstrap standard error,
- confidence interval,
- deterministic seed,
- SHA-256 identity.

The default seed is derived from canonical scientific inputs, so logically
identical inputs produce identical bootstrap results.

## Effect sizes

J4 provides:

- Cohen's d for unpaired comparisons,
- paired standardized mean difference for matched comparisons.

Magnitude labels are:

- negligible,
- small,
- medium,
- large,
- infinite for zero-variance separation.

These labels are descriptive conventions, not scientific conclusions.

## Hypothesis tests

J4 provides dependency-free normal-approximation tests:

- Welch-style normal approximation for unpaired samples,
- paired normal approximation for aligned observations.

Each test records:

- statistic,
- two-sided p-value,
- alpha,
- reject-null flag,
- SHA-256 identity.

These are explicitly named approximations; J4 does not mislabel them as exact
Student-t inference.

## Multiple comparisons

Holm-Bonferroni adjustment is applied across the generated pairwise tests.

The report stores the adjusted p-value alongside the original test result.

## Pair alignment

Paired inference aligns two targets by:

- canonical matrix coordinate,
- repetition number,
- metric identity.

At least two aligned pairs are required.

## Inference report

`InferenceReport` contains:

- study identity,
- matrix identity,
- target bootstrap uncertainty,
- pairwise effect sizes,
- hypothesis-test evidence,
- adjusted p-values,
- alpha,
- confidence level,
- paired/unpaired mode,
- deterministic SHA-256 identity.

Observation ordering does not change report identity.

## Scientific boundary

J4 quantifies uncertainty and inferential evidence.

It does not yet:

- produce overall model rankings,
- combine metrics into one score,
- compute Pareto fronts,
- optimize trade-offs,
- declare a globally "best" model.

Those belong to J5.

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
