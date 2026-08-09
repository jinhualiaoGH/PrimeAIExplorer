# PrimeAIExplorer Phase K8 — Scientific Campaign Integration & Architecture Freeze

## Purpose

K8 closes Phase K.

K1-K7 introduced the scientific-campaign lifecycle:

- K1 campaign contracts,
- K2 materialization and run graph,
- K3 automated execution,
- K4 durable state and resume,
- K5 observation adaptation,
- K6 automated comparative analysis,
- K7 result synthesis and publication artifacts.

K8 adds no new scientific interpretation layer.

Its responsibility is to prove that the complete architecture forms one
deterministic, provenance-preserving scientific lifecycle and to freeze the
public Phase K contract.

## Integration boundary

K8 consumes the already validated K1-K6 artifacts and invokes the K7 synthesis
boundary:

    campaign
       ↓
    graph
       ↓
    state
       ↓
    observation batch
       ↓
    comparative analysis
       ↓
    K7 scientific result
       ↓
    publication bundle
       ↓
    K8 integration identity

## PhaseKIntegrationResult

The canonical K8 result binds:

- campaign SHA,
- graph SHA,
- state SHA,
- K5 observation batch SHA,
- K6 analysis pipeline SHA,
- K7 scientific result SHA,
- K7 publication bundle SHA,
- Phase K architecture manifest SHA,
- publication artifact names and SHA-256 digests.

These identities produce one deterministic `integration_sha256`.

## Architecture manifest

K8 freezes an explicit Phase K public-contract manifest.

The manifest records:

- architecture ID,
- architecture version,
- required K1-K8 phase tags,
- required public API symbols.

The manifest is order invariant and has its own deterministic SHA-256 identity.

## Public API validation

`validate_phase_k_public_api()` checks that the public `scientific_campaign`
module exposes the required Phase K symbols.

This is a structural freeze gate. Future development may extend Phase K, but
removing or silently renaming frozen public symbols must be treated as an
architecture change.

## End-to-end provenance

K8 validates that the following identities agree across phase boundaries:

    K1 campaign
        =
    K2 graph campaign
        =
    K4 state campaign
        =
    K5 observation campaign
        =
    K6 analysis campaign
        =
    K7 result campaign

and:

    K2 graph
        =
    K4 state graph
        =
    K5 observation graph
        =
    K6 analysis graph
        =
    K7 result graph

and:

    K4 state
        =
    K5 observation state
        =
    K6 analysis state
        =
    K7 result state

K8 also validates K6/K7 study, matrix, observation-batch, and analysis-pipeline
identity continuity.

## Execution vs scientific repetition

Phase K deliberately preserves the distinction discovered during K7
integration:

- K2 graph nodes represent execution work.
- J2 repetitions represent scientific experimental structure.

K8 freezes the current boundary rather than pretending those concepts are
identical.

Any future feature that explicitly maps execution attempts or campaign runs to
J2 repetitions must introduce a new versioned contract rather than changing
the frozen K1-K8 semantics silently.

## Phase K completion

After K8 passes:

- K8 focused tests,
- K1-K8 regression,
- full repository regression,
- local/remote branch and tag verification,

the repository may establish:

    v6.0.0-phase-k8

followed by the architecture-complete boundary:

    v6.0.0-phase-k-complete

The complete Phase K principle is:

    execute
       ↓
    preserve
       ↓
    observe
       ↓
    analyze
       ↓
    synthesize
       ↓
    verify
       ↓
    freeze
