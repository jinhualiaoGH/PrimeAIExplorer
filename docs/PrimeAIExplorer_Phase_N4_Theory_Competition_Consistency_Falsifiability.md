# PrimeAIExplorer Phase N4 — Theory Competition, Consistency & Falsifiability

N4 compares multiple N3 theory candidates without declaring scientific truth.

N4 evaluates each candidate across explicit dimensions:

- explanatory coverage;
- evidence support;
- parsimony;
- prediction distinctiveness;
- falsifiability;
- provenance independence;
- contradiction penalty.

The architecture is:

    N3 TheoryFormationResult
        ↓
    theory/model set validation
        ↓
    pairwise consistency assessment
        ↓
    candidate metric evaluation
        ↓
    contradiction penalty
        ↓
    composite score
        ↓
    disposition
        ↓
    TheoryCompetitionResult

Supported dispositions:

- LEADING
- COMPETITIVE
- WEAK
- REJECTED_INCONSISTENT
- REJECTED_UNFALSIFIABLE

A LEADING theory is only the strongest candidate under the current policy.
It is not declared true, confirmed, or accepted.

Consistency states:

- CONSISTENT
- TENSION
- CONTRADICTORY

N4 preserves N3 theory identities and does not mutate theories.

Frozen N4 invariants:

1. Competition requires at least two theories.
2. Theory/model sets must match N3 formation candidates.
3. Every score binds exactly one immutable theory identity.
4. Pairwise consistency assessment is orientation invariant.
5. Explanatory coverage is explicit.
6. Evidence support is explicit.
7. Parsimony is explicit.
8. Prediction distinctiveness is explicit.
9. Falsifiability is explicit.
10. Provenance independence is explicit.
11. Contradiction penalty is explicit.
12. Policy participates in competition identity.
13. Human-facing competition IDs do not define identity.
14. Equivalent inputs produce deterministic rankings and SHA identities.
15. N4 ranking never implies scientific truth.

Phase N roadmap:

    N1  Scientific Theory & Explanatory Model Contracts
    N2  Cross-Discovery Knowledge Synthesis
    N3  Automated Theory Formation
    N4  Theory Competition, Consistency & Falsifiability
    N5  Novel Prediction Generation
    N6  Autonomous Falsification & Critical Experiment Strategy
    N7  Scientific Research Strategy Learning
    N8  Theory–Discovery Integration & Architecture Freeze
