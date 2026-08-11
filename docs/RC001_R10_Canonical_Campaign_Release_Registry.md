# RC001 R10 — Canonical Campaign Release Registry & Lifecycle Governance

## 1. Purpose

R10 introduces canonical release registry and lifecycle governance for
reproducible RC001 scientific campaign releases produced by R9.

R10 does not alter an R9 release artifact.

It records governance state around immutable release identities.

## 2. Architectural Position

R8 — Scientific Result Publication and Web Observatory

R9 — Reproducible Scientific Campaign Release

R10 — Canonical Campaign Release Registry & Lifecycle Governance

R9 answers:

> What immutable scientific release was produced?

R10 answers:

> Which registered release is currently authoritative, and what is the
> complete governance history of that determination?

## 3. Core Principle

Release identity and release governance are separate concerns.

An R9 release remains immutable after creation.

R10 may change the governance status associated with that immutable
release without rewriting the release itself.

## 4. Lifecycle States

R10 defines four lifecycle states:

- registered
- canonical
- superseded
- revoked

The normal lifecycle is:

registered -> canonical -> superseded

A registered or canonical release may instead become revoked.

Superseded and revoked releases are terminal historical records.

## 5. Canonical Release

A registry may contain at most one canonical release.

Canonical means currently authoritative.

Canonical does not mean historically unique.

Previous releases remain preserved after supersession.

Example:

R9.1 -> superseded
R9.2 -> superseded
R9.3 -> canonical

All three release identities remain immutable and auditable.

## 6. Supersession

When a new registered release becomes canonical, an existing canonical
release is marked superseded and records the successor release ID.

This preserves an explicit scientific provenance chain.

## 7. Revocation

A release may be revoked when it should no longer be considered valid
for scientific use.

Revocation requires a reason.

Revocation does not delete or rewrite the underlying release.

## 8. Registry Fingerprint

The complete registry representation is deterministically serialized and
assigned a SHA-256 registry fingerprint.

This allows registry state to be independently verified for accidental
or unauthorized mutation.

## 9. Validation

Registry validation checks:

- schema identity
- campaign identity
- release ID uniqueness
- lifecycle state validity
- canonical-release uniqueness
- supersession successor presence
- registry fingerprint integrity

## 10. Scientific Provenance Contract

R10 preserves the distinction between:

1. immutable scientific artifacts;
2. release identity;
3. release governance state;
4. current canonical authority;
5. historical provenance.

No lifecycle operation deletes historical scientific identity.

## 11. R10 Source Contract

R10 consists of exactly seven source files:

- docs/RC001_R10_Canonical_Campaign_Release_Registry.md
- research_campaigns/rc001/r10_release_registry.py
- research_campaigns/rc001/r10_release_lifecycle.py
- research_campaigns/rc001/r10_registry_validation.py
- tests/test_rc001_r10_release_registry.py
- tests/test_rc001_r10_release_lifecycle.py
- tests/test_rc001_r10_registry_validation.py

## 12. Non-Goals

R10 does not:

- modify R9 release artifacts;
- regenerate R8 publications;
- execute model acquisition;
- reveal blinded identities;
- perform scientific scoring;
- delete superseded releases;
- delete revoked releases;
- silently replace canonical history.

## 13. Architectural Invariant

The central R10 invariant is:

> Scientific releases are immutable; authority is governed by an
> explicit, independently verifiable lifecycle registry.
