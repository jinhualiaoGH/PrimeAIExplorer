# PrimeAIExplorer Phase M4 — Automated Hypothesis Generation & Competition

## Purpose

M4 transforms M3-promoted discovery candidates into explicit, competing,
testable scientific hypotheses.

M4 is the first Phase M stage that moves beyond prioritizing interesting
structure and into formal scientific explanation.

Its governing rule is:

    a discovery candidate may motivate a hypothesis,
    but only discriminating predictions and evidence may support it.

## Architectural position

    M1 candidate contracts
        ↓
    M2 extraction & synthesis
        ↓
    M3 evaluation & ranking
        ↓
    PROMOTED candidates only
        ↓
    M4 automated hypothesis generation
        ↓
    competing hypotheses
        ↓
    discriminating predictions
        ↓
    evidence links
        ↓
    hypothesis competition

## Hypothesis families

For every eligible promoted candidate M4 can generate three competing
hypothesis families:

1. STRUCTURAL
   The candidate reflects persistent scientific structure.

2. NULL
   The candidate is consistent with stochastic or baseline behavior.

3. ARTIFACT
   The candidate is introduced by measurement, preprocessing, or analysis.

The NULL and ARTIFACT alternatives may be disabled explicitly by policy.

## Predictions

Every `ScientificHypothesis` must contain at least one
`HypothesisPrediction`.

Prediction relations include:

- increase,
- decrease,
- stable,
- shift,
- disappear,
- replicate.

Each prediction also carries normalized discriminating power.

A hypothesis without a prediction is invalid.

This prevents M4 from producing explanations that cannot in principle be
tested.

## Generation policy

`HypothesisGenerationPolicy` binds:

- minimum M3 candidate score,
- structural prior,
- null prior,
- artifact prior,
- whether null alternatives are generated,
- whether artifact alternatives are generated.

Only M3 records with decision `PROMOTE` and score at or above the generation
threshold are eligible.

## Generation provenance

`HypothesisGenerationResult` binds:

- research program identity,
- M1/M2 source candidate-batch SHA,
- M3 ranking SHA,
- M4 generation-policy SHA,
- generated hypothesis SHA identities.

The result produces `generation_sha256`.

## Evidence links

`HypothesisEvidenceLink` associates immutable evidence with a hypothesis.

It binds:

- evidence ID,
- evidence SHA,
- hypothesis SHA,
- signed support in [-1,1],
- evidence reliability in [0,1].

Positive support favors the hypothesis.

Negative support disfavors it.

Zero support is neutral.

## Competition

`ScientificHypothesisCompetitor` computes an evidence score from the
reliability-weighted signed evidence associated with each hypothesis.

Signed support is mapped from [-1,1] to [0,1]:

    evidence_score = (signed_support + 1) / 2

The final competition score is:

    competition_score =
        evidence_score * evidence_weight
      + prior_plausibility * prior_weight

## Competition decisions

M4 defines:

- SUPPORT
- HOLD
- REJECT

These are hypothesis-competition states, not scientific truth labels.

The default thresholds are:

    SUPPORT >= 0.70
    REJECT  < 0.35
    otherwise HOLD

## Determinism

M4 canonicalizes:

- hypothesis ordering,
- prediction ordering,
- evidence-link identities,
- competition record ordering,
- tie-breaking by SHA identity.

Equivalent inputs and policy reproduce the same generation and competition
SHA identities.

Human-facing generation and competition IDs are excluded from scientific
identity.

## Scientific boundary

M4 may state:

    "Hypothesis H1 currently receives stronger support than H2 under the
     supplied evidence and competition policy."

M4 may not state:

    "H1 is scientifically proven."

A supported hypothesis still requires experiment design, new observations,
and evidence accumulation in later Phase M stages.

## Phase M roadmap

    M1  Scientific Discovery Candidate Contracts
    M2  Discovery Candidate Extraction & Synthesis
    M3  Candidate Evaluation & Ranking
    M4  Automated Hypothesis Generation & Competition
    M5  Experiment Design from Hypotheses
    M6  Evidence Accumulation & Hypothesis Evolution
    M7  Discovery Provenance / Scientific Knowledge Graph
    M8  Autonomous Scientific Discovery Integration & Freeze

## Principle

A scientific discovery system should generate alternatives, not just favorite
explanations.

A hypothesis becomes scientifically useful when it makes predictions that can
distinguish it from its competitors.
