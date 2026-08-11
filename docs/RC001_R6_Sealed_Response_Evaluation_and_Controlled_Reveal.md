# RC001 R6 — Sealed-Response Evaluation and Controlled Reveal

## Objective

RC001 R6 introduces the evaluation and reveal boundary for the
controlled multi-model experiment.

The central scientific invariant is:

> Provider and model identity MUST remain unavailable to the evaluator
> until an explicit reveal authorization has occurred.

## R6.1 Blinded Evaluation

The blinded evaluation layer:

- loads sealed response artifacts;
- verifies identity information is absent;
- exposes blind identifiers rather than provider/model identifiers;
- evaluates responses deterministically;
- records evidence hashes and source provenance;
- does not modify source response artifacts.

## R6.2 Controlled Reveal

The reveal-control layer:

- requires explicit authorization;
- maps blind identifiers to provider/model identity;
- generates a deterministic reveal manifest;
- rejects duplicate blind identifiers;
- refuses destructive replacement of an existing reveal manifest.

Reveal is an explicit state transition. It is not part of evaluation.

## R6.3 Post-Reveal Comparative Analysis

The post-reveal layer:

- attaches provider/model identity to completed evaluation records;
- preserves evaluation scores and evidence hashes unchanged;
- supports provider/model-level comparative summaries;
- fails when a required blind identifier is absent from the reveal map.

## Scientific Control Contract

The following sequence is mandatory:

sealed response
    ->
identity-free blinded representation
    ->
evaluation
    ->
immutable evaluation evidence
    ->
explicit reveal authorization
    ->
identity mapping
    ->
post-reveal comparative analysis

The following sequence is prohibited:

provider/model identity
    ->
evaluation decision

No evaluation result may depend on provider identity.

## Non-Destructive Evidence Rule

R6 must not rewrite or mutate the sealed R5 response evidence.

Derived evaluation and reveal artifacts must be reproducible from the
same sealed evidence.

## Acceptance Criteria

R6 is acceptable only when:

1. identity leakage is rejected;
2. blinded evaluation is deterministic;
3. reveal requires explicit authorization;
4. duplicate reveal mappings are rejected;
5. reveal manifests are deterministic;
6. conflicting reveal-manifest rewrites are rejected;
7. evaluation scores remain unchanged after reveal;
8. provider/model summaries are generated only after reveal;
9. R2-R6 regression remains green;
10. full PrimeAIExplorer regression remains green.
