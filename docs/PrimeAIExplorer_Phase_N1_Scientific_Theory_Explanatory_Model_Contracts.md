# PrimeAIExplorer Phase N1 — Scientific Theory & Explanatory Model Contracts

## Purpose

N1 establishes the immutable contracts for PrimeAIExplorer Phase N:
Autonomous Scientific Theory Formation and Research Strategy.

Phase M answers:

    What scientifically interesting structure appears to be present?

Phase N asks:

    What explanatory theory could account for multiple discoveries,
    what else must that theory predict,
    and how can it be falsified?

N1 defines theory representation only. It does not yet autonomously synthesize
or rank theories.

## Architecture position

    Phase K — Scientific Campaign Execution
        ↓
    Phase L — Autonomous Research Program
        ↓
    Phase M — Autonomous Scientific Discovery
        ↓
    Phase N — Autonomous Scientific Theory Formation
        ↓
    N1 — Theory & Explanatory Model Contracts

## Fundamental boundary

A PrimeAIExplorer theory is not merely a high-scoring hypothesis.

A valid `ScientificTheory` must contain:

- explicit scope,
- explicit assumptions,
- explanatory mechanisms,
- evidence links,
- immutable Phase-M provenance,
- at least one testable prediction,
- at least one NOVEL prediction.

The contract therefore prevents a simple hypothesis label from being promoted
into a scientific theory without additional explanatory and predictive
structure.

## TheoryScope

Defines the theory's domain and optional named coordinates.

The coordinates are canonicalized and their names must be unique.

## TheoryAssumption

Every theory states its assumptions explicitly.

Each assumption records:

- statement,
- whether it is testable,
- source artifact identities.

Human-facing assumption IDs do not define scientific identity.

## TheoryMechanism

A mechanism represents an explanatory relationship rather than an observed
correlation.

Supported mechanism relations are:

- causes,
- mediates,
- constrains,
- transforms,
- corresponds.

Every mechanism requires one or more input concepts and one or more output
concepts.

## TheoryPrediction

Predictions are classified as:

- RETRODICTIVE — explains/reconstructs already known evidence;
- DERIVED — consequence of the theory within the current evidence domain;
- NOVEL — prediction intended for independent test.

Every prediction binds:

- statement,
- metric,
- derivation evidence SHA identities,
- validation evidence SHA identities,
- falsification condition.

### Novel-prediction provenance invariant

Derivation evidence and validation evidence must be disjoint.

A novel prediction therefore cannot claim independent validation using evidence
that was already used to derive it.

A NOVEL prediction must also state an explicit falsification condition.

## TheoryEvidenceLink

Theory evidence links retain:

- immutable evidence SHA,
- relation to the theory,
- strength,
- reliability,
- source Phase-M provenance graph SHA.

Relations are:

- supports,
- refutes,
- constrains,
- neutral.

## TheoryProvenance

Theory provenance requires:

- at least two discovery artifacts;
- at least one source hypothesis;
- at least one Phase-M provenance graph.

This establishes the cross-discovery nature of a theory.

A theory therefore cannot be constructed from a single isolated discovery and
still satisfy N1.

## ScientificTheory

A scientific theory binds:

- scope,
- assumptions,
- mechanisms,
- predictions,
- evidence,
- provenance,
- theory status.

Supported status values are:

- proposed,
- active,
- challenged,
- rejected,
- superseded.

The theory receives deterministic `theory_sha256`.

## ExplanatoryModel

An explanatory model binds a theory to the set of frozen discovery artifacts it
claims to explain.

It also records normalized:

- coverage,
- parsimony.

An explanatory model must cover at least two artifacts.

Validation prevents a model from claiming artifacts that do not exist in the
theory's immutable provenance.

## TheoryCandidateSet

A candidate set groups competing scientific theories and their explanatory
models.

It produces `candidate_set_sha256`.

Incoming order does not control identity.

## Frozen N1 invariants

1. A theory is not a hypothesis alias.
2. A theory requires multiple discovery sources.
3. Assumptions must be explicit.
4. Explanatory mechanisms must be explicit.
5. At least one novel prediction is mandatory.
6. Novel-prediction derivation and validation evidence must be disjoint.
7. Novel predictions require a falsification condition.
8. Evidence retains Phase-M provenance.
9. Theory construction never rewrites Phase-M scientific evidence.
10. Human-facing IDs do not control scientific identity.
11. Equivalent scientific content produces equivalent SHA identities.

## Phase N roadmap

    N1  Scientific Theory & Explanatory Model Contracts
    N2  Cross-Discovery Knowledge Synthesis
    N3  Automated Theory Formation
    N4  Theory Competition, Consistency & Falsifiability
    N5  Novel Prediction Generation
    N6  Autonomous Falsification & Critical Experiment Strategy
    N7  Scientific Research Strategy Learning
    N8  Theory–Discovery Integration & Architecture Freeze

## Principle

A useful scientific theory must do more than explain what is already known.

It must expose assumptions, connect multiple discoveries, provide explanatory
structure, generate consequences beyond its construction evidence, and remain
open to falsification.
