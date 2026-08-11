# RC001 R8 — Scientific Result Publication and Web Observatory

## Purpose

R8 publishes authoritative RC001 scientific results into a
deterministic, browser-consumable observatory representation.

R8 does not recompute R7 scientific results.

## Scientific authority

R7 remains authoritative for:

- blinded comparative scoring;
- ranking;
- pairwise comparison;
- uncertainty estimation;
- reveal auditing;
- reveal invariance.

R8 is a publication and presentation layer.

## Pre-reveal invariant

No provider or model identity may occur anywhere in a
browser-delivered pre-reveal publication artifact.

This restriction applies to serialized JSON as well as HTML.

## Controlled reveal

Provider and model identity may be attached only to a
post-reveal publication produced from an authorized reveal
workflow.

The scientific fingerprint is preserved across reveal.

## Publication artifacts

The observatory bundle contains:

- index.html
- publication.json
- manifest.json

The manifest records SHA-256 fingerprints of published files.

## Architectural boundary

Scientific computation and web presentation are deliberately
separated.

The browser does not calculate rankings, scores, uncertainty,
or reveal invariance.

It renders authoritative publication artifacts.

## Determinism

Equivalent scientific input produces equivalent publication
JSON and equivalent observatory output.

## Provenance

The scientific fingerprint connects the web publication to the
underlying R7 scientific state.

The web manifest independently fingerprints browser-delivered
artifacts.

## Security property

Pre-reveal safety is enforced at serialization time rather than
only at display time.

Therefore hidden HTML elements, JavaScript variables, JSON
payloads, and browser developer tools cannot expose provider or
model identity because those identities are absent from the
pre-reveal publication itself.
