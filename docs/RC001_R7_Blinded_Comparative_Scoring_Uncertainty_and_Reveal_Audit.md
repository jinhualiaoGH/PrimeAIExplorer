# RC001 R7 — Blinded Comparative Scoring, Uncertainty, and Reveal Audit

## Objective

RC001 R7 establishes the scientific comparison layer above the frozen
R6 sealed-response evaluation and controlled-reveal boundary.

Its central invariant is:

> All comparative scores, pairwise differences, uncertainty estimates,
> and ranking decisions MUST be computed using blind identifiers before
> provider/model identity is revealed.

Reveal may attach identity. Reveal MUST NOT alter numerical results.

## R7.1 Blinded Comparative Scoring

R7 aggregates completed R6 EvaluationRecord objects by blind identifier.

The layer supports:

- mean score per blind identifier;
- evaluation counts;
- pass/fail counts;
- deterministic ranking;
- paired comparison using common case identifiers;
- win/tie/loss counts;
- mean paired score difference.

Provider or model identity is not an input to these calculations.

## R7.2 Uncertainty

R7 provides deterministic uncertainty estimation.

The initial contract includes:

- arithmetic mean;
- deterministic bootstrap confidence intervals;
- paired score differences;
- ranking-stability measurement.

Bootstrap reproducibility is controlled by an explicit seed.

## R7.3 Reveal Audit

R7 creates a pre-reveal analytical artifact before identity is attached.

After controlled R6 reveal:

- provider/model identity may be attached;
- rank must remain unchanged;
- score must remain unchanged;
- evaluation counts must remain unchanged;
- pass/fail counts must remain unchanged.

R7 computes hashes over the pre- and post-reveal numerical projections.
Those hashes must match.

## Scientific Sequence

R5 execution/acquisition
    ->
R5 sealing
    ->
R6 identity-free evaluation
    ->
R7 blind-ID comparative scoring
    ->
R7 uncertainty analysis
    ->
R7 pre-reveal analytical hash
    ->
R6 controlled reveal
    ->
R7 identity attachment
    ->
R7 numerical invariance audit

## Prohibited Sequence

provider/model identity
    ->
comparative scoring
    ->
ranking

Identity must not participate in pre-reveal analysis.

## Acceptance Criteria

R7 is accepted only when:

1. aggregation operates using blind IDs only;
2. pairwise comparison uses paired cases only;
3. deterministic ranking has stable tie-breaking;
4. bootstrap results reproduce under the same seed;
5. uncertainty contracts reject invalid configuration;
6. pre-reveal artifacts are deterministic;
7. identity attachment preserves scores;
8. missing identity mappings fail closed;
9. score changes after reveal are detected;
10. ranking changes after reveal are detected;
11. R5-R7 regression remains green;
12. full PrimeAIExplorer regression remains green.
