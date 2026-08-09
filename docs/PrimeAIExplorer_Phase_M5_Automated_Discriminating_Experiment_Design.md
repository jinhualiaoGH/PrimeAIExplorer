# PrimeAIExplorer Phase M5 — Automated Discriminating Experiment Design

## Purpose

M5 converts the competing hypotheses and predictions from M4 into reproducible
experiment designs.

M5 answers:

    What experiment would most efficiently distinguish among the competing
    scientific explanations?

Its governing rule is:

    Do not design an experiment merely to confirm the leading hypothesis.
    Design experiments that can discriminate among competing hypotheses.

## Architectural position

    M1 candidate contracts
        ↓
    M2 extraction & synthesis
        ↓
    M3 candidate evaluation
        ↓
    M4 hypothesis generation & competition
        ↓
    M5 discriminating experiment design
        ↓
    ranked experiment plans
        ↓
    M6 execution / evidence accumulation

## Core contracts

### ExperimentalFactor

Represents a manipulated, controlled, or blocking experimental factor.

Every factor requires at least two explicit levels.

### ExperimentalControl

Represents baseline, negative, positive, or process controls.

M5 requires controls in every valid design.

### ExperimentalMeasurement

Specifies:

- metric ID,
- expected measurement direction,
- minimum effect,
- measurement description.

### HypothesisDiscriminationTarget

Binds an experiment directly to two distinct competing hypothesis SHA
identities and the prediction SHA identities used to discriminate between them.

This is the central M5 scientific contract.

An experiment without an explicit discrimination target is invalid.

### ExperimentResourceEstimate

Binds:

- run count,
- cost units,
- wall-time units.

This allows experiment selection to account for scientific value and resource
efficiency simultaneously.

### ScientificExperimentDesign

A design binds:

- M4 generation SHA,
- M4 competition SHA,
- factors,
- controls,
- measurements,
- discrimination targets,
- replication count,
- randomization policy,
- resource estimate,
- expected information gain.

The design produces `design_sha256`.

## Automated design

`AutomatedExperimentDesigner` inspects the M4 competing hypotheses and builds
pairwise discriminating designs.

For each hypothesis pair it:

1. combines the relevant predictions;
2. estimates discrimination strength;
3. constructs hypothesis-condition and replication factors;
4. creates baseline and processing controls;
5. creates measurements from prediction metrics;
6. estimates resources;
7. estimates expected information gain;
8. emits an immutable design.

Designs failing the discrimination or information-gain threshold are rejected
before evaluation.

## Evaluation

`ExperimentDesignEvaluator` scores every candidate design on:

- discrimination strength,
- expected information gain,
- resource efficiency.

The evaluator then assigns:

- SELECT
- HOLD
- REJECT

SELECT means the design is scientifically useful and within policy budget.

HOLD means the design is scientifically acceptable but outside the current
resource envelope.

REJECT means the design lacks sufficient discriminatory or information value.

## Determinism

M5 canonicalizes:

- design ordering,
- factor ordering,
- control ordering,
- measurement ordering,
- discrimination-target ordering,
- design evaluations,
- SHA-based tie-breaking.

Equivalent M4 inputs and M5 policy reproduce the same design/result SHA
identities.

## Scientific boundary

M5 does not execute experiments.

It creates reproducible specifications for experiments that are capable of
distinguishing among competing scientific explanations.

Execution, observation, and evidence accumulation belong to later stages.

## Phase M roadmap

    M1  Scientific Discovery Candidate Contracts
    M2  Discovery Candidate Extraction & Synthesis
    M3  Candidate Evaluation & Ranking
    M4  Automated Hypothesis Generation & Competition
    M5  Automated Discriminating Experiment Design
    M6  Experiment Execution & Evidence Accumulation
    M7  Discovery Provenance / Scientific Knowledge Graph
    M8  Autonomous Scientific Discovery Integration & Freeze

## Principle

Confirmation is not discrimination.

A scientifically useful experiment should be capable of changing which
hypothesis is preferred.
