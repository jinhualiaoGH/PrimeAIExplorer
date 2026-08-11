# RC001 R9 — Reproducible Scientific Campaign Release

## Purpose

R9 establishes the canonical scientific release boundary for RC001.

R9 does not replace or recompute R5–R8 scientific functionality.
It packages and verifies the outputs produced by those frozen stages.

## Architectural Position

R5 — controlled model execution and acquisition

R6 — blinded evaluation and controlled reveal

R7 — blinded comparison, uncertainty, and reveal audit

R8 — scientific publication and Web observatory

R9 — reproducible scientific campaign release

## Core Release Artifacts

An R9 release contains:

- scientific evidence artifacts;
- publication artifacts;
- Web observatory artifacts;
- a human-readable release report;
- a machine-readable release manifest.

## Scientific Fingerprint

The R8 scientific fingerprint is carried into R9 unchanged.

R9 MUST NOT produce a new scientific result merely by packaging it.

## Release Fingerprint

R9 computes a distinct release fingerprint over the canonical
release manifest.

The scientific fingerprint identifies the scientific result.

The release fingerprint identifies the reproducible package.

These two concepts are deliberately separate.

## Artifact Integrity

Every artifact listed in the release manifest records:

- relative path;
- semantic role;
- byte length;
- SHA-256 digest.

A release is valid only when every artifact independently matches
its manifest record.

## Git Provenance

Every release records:

- source Git commit;
- source Git tag.

This connects the release package to the exact PrimeAIExplorer
implementation used to produce it.

## Non-Destructive Rule

Existing release artifacts and manifests may not be silently
overwritten with different content.

Conflicting rewrites fail closed.

## Reveal Boundary

R9 verifies that:

- the pre-reveal publication is sealed;
- the post-reveal publication is revealed;
- both carry the same scientific fingerprint.

The release layer therefore preserves the R6–R8 reveal invariant.

## Reproducibility Contract

A third party possessing an R9 release bundle can independently:

1. read the release manifest;
2. verify every artifact SHA-256;
3. verify artifact byte lengths;
4. verify the release fingerprint;
5. recover the scientific fingerprint;
6. recover the source Git commit and tag;
7. verify the pre/post reveal scientific identity.

## Acceptance Criteria

R9 is accepted only when:

1. manifest generation is deterministic;
2. manifest artifact ordering is deterministic;
3. duplicate artifact paths are rejected;
4. path traversal is rejected;
5. conflicting artifact rewrites fail closed;
6. release materialization is idempotent;
7. every artifact can be independently verified;
8. tampering is detected;
9. source Git provenance is verifiable;
10. reveal-state invariance is preserved;
11. R2–R9 regression remains green;
12. full PrimeAIExplorer regression remains green.
