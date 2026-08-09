# PrimeAIExplorer Phase M2 — Discovery Candidate Extraction & Synthesis Engine

## Purpose

M2 is the first active discovery stage in Phase M.

M1 defines the immutable scientific discovery candidate contracts.

M2 converts structured scientific observations into canonical M1 discovery
candidates while preserving provenance, determinism, threshold policy, and the
distinction between observation and scientific interpretation.

M2 does not generate hypotheses and does not validate scientific claims.

## Architectural position

    Phase J / K / L scientific artifacts
                ↓
    structured discovery observations
                ↓
    M2 extraction and synthesis
                ↓
    M1 ScientificDiscoveryCandidate
                ↓
    M3 hypothesis generation

## DiscoveryObservation

A `DiscoveryObservation` binds:

- observation ID,
- metric ID,
- observed value,
- reference value,
- normalized strength,
- semantic relation,
- source artifact SHA-256,
- description.

The relation vocabulary is:

- above expected,
- below expected,
- shift,
- stable,
- discontinuity,
- association.

Each observation produces `observation_sha256`.

## CandidateExtractionPolicy

The extraction policy controls:

- minimum signal strength,
- minimum candidate salience,
- default novelty,
- default reproducibility,
- whether observations with the same metric/relation/source are synthesized
  into one candidate.

The policy is immutable and hash-addressable.

## Relation-to-candidate mapping

M2 maps observation semantics into M1 candidate kinds:

    above_expected  -> pattern
    below_expected  -> pattern
    shift           -> regime
    stable          -> invariant
    discontinuity   -> anomaly
    association     -> relationship

The mapping is explicit and deterministic.

## Synthesis

When synthesis is enabled, observations with the same:

- metric,
- relation,
- source artifact,

are merged into one candidate.

Each contributing observation becomes an M1 `DiscoverySignal`.

Candidate salience is the mean normalized strength of the contributing
observations.

Novelty and reproducibility are taken from the extraction policy.

## Provenance

Every generated candidate retains:

- the source artifact,
- the contributing observation-derived signals,
- candidate SHA,
- batch SHA,
- extraction policy SHA,
- observation SHA set,
- extraction SHA.

`CandidateExtractionRecord` explicitly maps observation SHA identities to the
candidate SHA identity they produced.

## Determinism

M2 canonicalizes:

- source artifact order,
- observation processing order,
- synthesis-group order,
- candidate order,
- extraction records.

Equivalent scientific inputs and policy therefore reproduce the same batch and
extraction SHA identities.

Human-facing batch and extraction IDs are intentionally excluded from
scientific identity.

## Rejection rules

M2 rejects:

- missing source artifacts,
- missing observations,
- malformed observation values,
- malformed provenance SHA values,
- duplicate source SHA identities,
- duplicate observation IDs,
- duplicate scientific observations,
- observations referencing artifacts outside provenance,
- invalid extraction policy types,
- extraction batches in which no observation satisfies policy thresholds.

## Scientific boundary

M2 performs candidate extraction, not truth assignment.

The output means:

    "This structured observation is sufficiently interesting to be represented
     as a scientific discovery candidate."

It does not mean:

    "The candidate is true."

That distinction remains reserved for later hypothesis and evidence stages.

## Phase M roadmap

    M1  Scientific Discovery Candidate Contracts
    M2  Discovery Candidate Extraction & Synthesis Engine
    M3  Automated Hypothesis Generation
    M4  Hypothesis Competition & Ranking
    M5  Experiment Design from Hypotheses
    M6  Evidence Accumulation & Hypothesis Evolution
    M7  Discovery Provenance / Scientific Knowledge Graph
    M8  Autonomous Scientific Discovery Integration & Freeze

## Principle

M2 may synthesize observations into candidates.

Only later evidence stages may elevate candidates into stronger scientific
status.
