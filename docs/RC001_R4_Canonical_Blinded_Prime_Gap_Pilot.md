# RC001 R4 â€” Canonical Blinded Prime-Gap Pilot Dataset & Experimental Manifest

## Scientific objective

R4 materializes the first real blinded experiment dataset for:

**RC001-E1 â€” Next-value prediction from consecutive prime-gap windows.**

The pilot uses 20 deterministic shared target anchors and five context lengths:
W4, W8, W16, W32, and W64, producing 100 model-visible evaluations.

## Selection rule

Target anchors are selected using deterministic stratified uniform sampling over the
eligible source-index range. The selector receives only:

- source length;
- maximum window;
- anchor count;
- public seed.

It does not receive or condition on prime-gap target values.

## Blinding rule

Each target is committed using the frozen R2/R3 protocol and a per-case nonce derived
with HMAC-SHA256 from a private 256-bit master secret.

Public artifacts contain:

- case identity;
- source gap index;
- observation window;
- prompt;
- prompt SHA-256;
- salted target commitment;
- experimental design and source hashes.

Private artifacts contain:

- actual target value;
- reveal nonce;
- target commitment.

The master secret itself is stored outside the repository/public pilot directory.

## Pilot outputs

`public/blinded_cases.jsonl`
`public/pilot_manifest.json`
`public/anchor_index.json`
`private/hidden_targets.jsonl`

The private target store must never be supplied to model execution.

## Model response contract

```json
{
  "prediction": <integer>,
  "confidence": <integer from 0 to 100>,
  "explanation": "<brief explanation>"
}
```

## Canonical pilot design

- campaign: RC001
- experiment: RC001-E1
- anchors: 20
- windows: 4, 8, 16, 32, 64
- cases: 100
- selection seed: 20260725
- same blinded case payload across model families
- no target reveal before immutable response sealing

## Historical EXP-000001 alignment

The canonical R4 pilot preserves the recovered EXP-000001
experimental design contract:

- dataset: DS-EXP000001-001
- dataset version: 0.1.0
- window sizes: 4, 8, 16, 32, 64
- shared target anchors: 20
- total model-visible cases: 100
- deterministic seed: 20260725
- historical sieve limit: 200,000
- paired-target design: every target is evaluated at every window size

Target selection reproduces the historical deterministic algorithm:
eligible target indices are sampled without replacement using
`random.Random(20260725).sample(...)` and then sorted.

R4 adds cryptographic blinding, target commitments, private target
storage, integrity manifests, and tamper verification without changing
the underlying EXP-000001 scientific sampling design.
