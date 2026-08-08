# PrimeAIExplorer Phase J7 — Scientific Hypothesis & Evidence Engine

## Purpose

J7 is the interpretation boundary of Phase J.

J6 discovers structural patterns. J7 converts selected discoveries into
explicit hypotheses and structured evidence arguments without silently
upgrading a pattern into a scientific conclusion.

The core distinction is:

    observation / discovery
        ≠
    hypothesis
        ≠
    supported hypothesis
        ≠
    causal explanation

J7 preserves those boundaries explicitly.

## Hypothesis contracts

`ScientificHypothesis` records:

- deterministic hypothesis ID,
- hypothesis kind,
- natural-language statement,
- subject identities,
- canonical metadata,
- SHA-256 identity.

Supported kinds are:

- anomaly,
- cluster,
- regime,
- dominance,
- performance.

## Evidence records

Every `EvidenceRecord` binds a hypothesis to:

- source layer,
- source SHA-256,
- evidence type,
- polarity,
- strength,
- summary,
- metadata.

Evidence polarity is one of:

- supports,
- contradicts,
- neutral.

Strength is bounded to [0, 1].

J7 never discards the upstream source identity from which an evidence claim was
derived.

## Evidence assessment

`assess_evidence` aggregates evidence into:

- support score,
- contradiction score,
- neutral score,
- deterministic evidence inventory,
- hypothesis status.

Possible statuses:

- proposed,
- supported,
- mixed,
- contradicted,
- insufficient.

The default automated assessment does not claim probability of truth. It is a
transparent evidence-balance rule.

## Discovery-derived hypotheses

J7 can deterministically propose hypotheses from J6:

### Anomaly hypothesis

Created only for J6 targets already flagged anomalous.

### Cluster hypothesis

Created for J6 clusters containing at least two targets.

### Regime hypothesis

Created only for triggered J6 regime transitions.

Each generated hypothesis retains discovery metadata.

## Discovery-derived evidence

J7 can generate structural evidence from J6:

- anomaly score evidence,
- cluster-membership evidence,
- regime-transition evidence.

These evidence records point directly to the J6 report SHA.

Custom hypotheses and custom evidence can also be supplied by callers, allowing
future J7 extensions to incorporate J4 inferential evidence, J5 dominance
evidence, external validation, or replicated studies.

## Scientific evidence report

`ScientificEvidenceReport` contains:

- study identity,
- J6 discovery-report SHA,
- J5 ranking-report SHA,
- optional J4 inference-report SHA,
- canonical hypothesis/evidence bundles,
- evidence assessments,
- deterministic report SHA-256.

Input hypothesis and evidence ordering does not affect report identity.

## Provenance contract

J7 verifies:

    J6.ranking_report_sha256
        ==
    supplied J5.report_sha256

and, when J4 inference is supplied:

    J4.study_sha256
        ==
    J6.study_sha256

This prevents scientific interpretation from silently mixing evidence from
different experiments.

## Scientific boundary

J7 may propose and assess hypotheses.

It does not:

- assert causality,
- invent mechanisms,
- upgrade association to explanation,
- rewrite contradictory evidence as support,
- hide insufficient evidence,
- publish a final observatory snapshot.

Those responsibilities remain outside J7.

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
    J8 Comparative Science Observatory + Architecture Freeze
