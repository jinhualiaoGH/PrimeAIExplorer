# RC001 R3 — Adversarial Blinding & Leakage Validation

## Purpose

R3 attacks the uncommitted R2 protocol before any research-control freeze.

The adversarial suite covers:

- target-field alias normalization;
- deeply nested target-bearing fields;
- non-JSON-safe payload smuggling;
- reveal-nonce exposure in prompts and nested payloads;
- target commitment substitution;
- cross-case response swapping;
- cross-case reveal swapping;
- same-case response/reveal mismatches;
- early reveal attempts;
- boolean and malformed sequence values;
- prompt/response/commitment identity substitution;
- post-reveal field tampering;
- deterministic replay identity behavior;
- low-entropy target commitment hardening;
- scoring without prediction;
- end-to-end valid control flow.

## R3 hardening

R3 strengthens only the still-uncommitted RC001 control layer:

- `research_campaigns/rc001/validation.py`
- `research_campaigns/rc001/protocol.py`

No frozen Phase-N source is modified.

## Important boundary statement

SHA-256 identities provide deterministic integrity/provenance identities, not digital
signatures or adversary authentication. The salted target commitment prevents trivial
offline guessing of low-entropy targets as long as the reveal nonce remains secret
until reveal.

## Freeze recommendation after R3

If R2 focused tests, R3 adversarial tests, frozen Phase-N regression, and full
PrimeAIExplorer regression all remain green, freeze R2+R3 together as one RC001
research-control boundary.
