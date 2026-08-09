# PrimeAIExplorer Phase M3 — Scientific Discovery Candidate Evaluation & Ranking

## Purpose

M3 evaluates and ranks the canonical discovery candidates produced by M1/M2.

M3 answers:

    Which discovery candidates deserve further scientific investigation,
    and why?

M3 does not convert a candidate into a validated scientific claim.

The governing distinction remains:

    observation
        ↓
    discovery candidate
        ↓
    evaluation / ranking
        ↓
    hypothesis generation
        ↓
    evidence accumulation
        ↓
    validated scientific result

## Architectural position

    M1 candidate contracts
        ↓
    M2 extraction & synthesis
        ↓
    M3 deterministic evaluation & ranking
        ↓
    M4 hypothesis generation / competition

## Evaluation policy

`CandidateEvaluationPolicy` defines normalized weights for:

- salience,
- novelty,
- reproducibility,
- mean signal strength.

The weights must sum to exactly 1.0.

The policy also defines:

- promote threshold,
- reject threshold.

The reject threshold must be strictly below the promote threshold.

The interval between the thresholds is the HOLD region.

## Score

M3 computes:

    score =
        salience * salience_weight
      + novelty * novelty_weight
      + reproducibility * reproducibility_weight
      + mean_signal_strength * signal_strength_weight

The score is bounded to [0,1].

## Decision states

M3 defines exactly three evaluation decisions:

- PROMOTE
- HOLD
- REJECT

Semantics:

    score >= promote_threshold
        -> PROMOTE

    score < reject_threshold
        -> REJECT

    otherwise
        -> HOLD

`PROMOTE` means the candidate deserves further investigation.

It does not mean the candidate has been scientifically validated.

## Ranking

Candidates are sorted by:

1. evaluation score descending;
2. candidate SHA-256 ascending as the deterministic tie-breaker.

Ranks are contiguous from 1.

The ranking is therefore invariant to the incoming candidate order.

## Provenance

Every `CandidateEvaluationRecord` binds:

- candidate SHA-256,
- mean signal strength,
- score,
- decision,
- rank.

The external candidate ID is carried for usability but is not part of
evaluation scientific identity.

`CandidateRankingResult` additionally binds:

- research program identity,
- source candidate-batch SHA,
- evaluation-policy SHA,
- ordered evaluation-record SHA identities.

The final ranking produces `ranking_sha256`.

## Immutability

M3 never mutates:

- the source `DiscoveryCandidateBatch`,
- any M1 candidate,
- any M2 provenance identity.

M3 creates a new immutable evaluation layer above those artifacts.

## Determinism

Equivalent:

- candidate content,
- candidate batch,
- evaluation policy,

must reproduce the same ranking SHA regardless of input ordering or
human-facing ranking ID.

## Scientific boundary

M3 may say:

    "Candidate A is currently more promising than Candidate B under policy P."

M3 may not say:

    "Candidate A is true."

Promotion is a research-priority decision, not a truth assignment.

## Phase M roadmap

    M1  Scientific Discovery Candidate Contracts
    M2  Discovery Candidate Extraction & Synthesis Engine
    M3  Scientific Discovery Candidate Evaluation & Ranking
    M4  Automated Hypothesis Generation & Competition
    M5  Experiment Design from Hypotheses
    M6  Evidence Accumulation & Hypothesis Evolution
    M7  Discovery Provenance / Scientific Knowledge Graph
    M8  Autonomous Scientific Discovery Integration & Freeze

## Principle

Interesting structure should be ranked before expensive scientific resources
are committed to it.

Ranking determines what deserves investigation.

Evidence determines what deserves belief.
