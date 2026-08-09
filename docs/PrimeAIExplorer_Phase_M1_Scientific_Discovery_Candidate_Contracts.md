# PrimeAIExplorer Phase M1 — Scientific Discovery Candidate Contracts

## Purpose

M1 begins PrimeAIExplorer Phase M: Autonomous Scientific Discovery & Hypothesis
Evolution.

M1 defines the immutable contract boundary between scientific observation and
later hypothesis generation.

The governing rule is:

    observation
        ≠
    discovery candidate
        ≠
    hypothesis
        ≠
    evidence
        ≠
    validated result

A discovery candidate is therefore a structured statement that something
scientifically interesting may be present. It is not yet a scientific claim.

## Architectural position

    Phase K
      campaign execution / observation / comparative analysis
        ↓
    Phase L
      autonomous research-program control
        ↓
    M1
      scientific discovery candidate contracts
        ↓
    M2
      candidate discovery / screening engine
        ↓
    M3
      hypothesis generation

## Core contracts

### ScientificArtifactRef

Binds a discovery candidate to an immutable upstream artifact.

Fields:

- artifact type,
- artifact ID,
- artifact SHA-256,
- provenance role.

The role may be:

- primary,
- supporting,
- context.

The reference is intentionally generic so future M2 engines can consume
artifacts from Phase J, K, L, or later scientific subsystems without coupling
M1 to one producer.

### DiscoverySignal

Represents a quantitative observation contributing to candidate discovery.

Fields:

- signal ID,
- metric ID,
- numeric value,
- normalized strength in [0,1],
- optional description.

Each signal has its own deterministic SHA-256 identity.

### DiscoveryScope

Describes where the candidate applies.

It contains:

- scientific domain,
- canonical coordinate key/value pairs.

Examples include:

    domain = prime-gap-geometry
    coordinates:
        scale = cross-scale
        representation = normalized-gap

The contract is generic and is not restricted to prime-distribution research.

### ScientificDiscoveryCandidate

Represents one pre-hypothesis scientific candidate.

Candidate kinds are:

- pattern,
- anomaly,
- regime,
- relationship,
- invariant,
- predictive signal.

Each candidate binds:

- candidate kind,
- title,
- candidate statement,
- scope,
- immutable source artifacts,
- quantitative discovery signals,
- salience,
- novelty,
- reproducibility,
- canonical tags.

Salience, novelty, and reproducibility are normalized values in [0,1].

The human-facing `candidate_id` is not part of scientific identity.
Equivalent scientific content therefore hashes identically even if assigned a
different external ID.

### DiscoveryCandidateBatch

Represents a canonical set of discovery candidates associated with one frozen
research program boundary.

It binds:

- program ID,
- program SHA-256,
- batch-level source artifacts,
- candidate SHA-256 identities.

Every candidate source must be contained in the batch provenance set.

The batch itself produces `batch_sha256`.

## Determinism

M1 canonicalizes:

- source ordering,
- signal ordering,
- scope coordinates,
- tags,
- candidate ordering,
- source-artifact ordering.

Equivalent scientific content must therefore produce equivalent SHA identities
regardless of input order.

## Provenance

M1 rejects:

- malformed SHA values,
- duplicate source artifacts,
- duplicate signal IDs,
- candidates without sources,
- candidates without signals,
- candidate sources outside batch provenance,
- duplicate scientific candidates,
- duplicate candidate IDs during batch validation.

## Scientific meaning

M1 deliberately does not include:

- automated candidate detection,
- candidate ranking,
- hypothesis generation,
- hypothesis truth status,
- statistical confirmation,
- publication claims.

Those belong to later Phase M stages.

## Phase M roadmap

    M1  Scientific Discovery Candidate Contracts
    M2  Pattern / Anomaly / Regime Candidate Engine
    M3  Automated Hypothesis Generation
    M4  Hypothesis Competition & Ranking
    M5  Experiment Design from Hypotheses
    M6  Evidence Accumulation & Hypothesis Evolution
    M7  Discovery Provenance / Scientific Knowledge Graph
    M8  Autonomous Scientific Discovery Integration & Freeze

## Principle

The discovery engine may propose.

Only accumulated evidence may justify stronger scientific status.

PrimeAIExplorer therefore preserves the distinction between interesting
structure and scientific conclusion from the first Phase M contract.
