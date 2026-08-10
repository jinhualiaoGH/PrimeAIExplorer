# RC001 R2 — Blinded Evaluation Protocol

R2 adds the smallest research-specific control required by RC001:
a cryptographically auditable response-seal-before-target-reveal boundary.

Prime-gap targets have low entropy, so R2 uses a salted commitment:
`SHA256(case_id, actual_value, secret reveal_nonce)`.

Required ordering:
1. Commit hidden target.
2. Materialize BlindedCase.
3. Send only model-visible payload.
4. Receive/parse response with no target access.
5. Seal response SHA-256.
6. Reveal target only after seal sequence.
7. Verify target commitment and response identity.
8. Score only after verified reveal.

R2 does not modify Phase N, H1-H8, N9, batch_runner, behavioral_evaluation,
or provider adapters.
