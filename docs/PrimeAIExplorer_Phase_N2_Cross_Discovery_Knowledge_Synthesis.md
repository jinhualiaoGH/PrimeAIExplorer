# PrimeAIExplorer Phase N2 — Cross-Discovery Knowledge Synthesis

## Purpose

N2 converts multiple provenance-preserving Phase-M discoveries into a deterministic cross-discovery knowledge structure. N2 does **not** construct a scientific theory; it produces structured theory-construction inputs for N3.

## Architectural position

    Phase M — Autonomous Scientific Discovery
        ↓
    N1 — Theory & Explanatory Model Contracts
        ↓
    N2 — Cross-Discovery Knowledge Synthesis
        ↓
    N3 — Automated Theory Formation

## Core contracts

`DiscoveryKnowledgeRef` preserves discovery SHA, provenance-graph SHA, domain, metrics, mechanism terms, and scope terms.

`CrossDiscoveryRelationship` represents pairwise relations: REINFORCING, COMPLEMENTARY, CONTRADICTORY, SHARED_MECHANISM, SHARED_SCOPE, or INDEPENDENT. N2 detects positive/shared/independent relations deterministically. CONTRADICTORY is frozen as a first-class contract for later evidence-aware synthesis and is never fabricated from mere absence of overlap.

`SynthesisCluster` represents recurring EVIDENCE, MECHANISM, SCOPE, or TENSION structure. N2 currently materializes evidence, mechanism, and scope clusters.

`CrossDiscoverySynthesisPolicy` controls minimum relationship strength, minimum cluster coherence, and whether independent pair relations are retained.

`CrossDiscoverySynthesisEngine` canonicalizes discovery order, compares all pairs, detects overlap, creates deterministic relationships and clusters, validates provenance references, and returns one immutable `CrossDiscoveryKnowledgeSynthesis` artifact.

## Scientific boundary

A relationship is not causality. A cluster is not a theory. A recurring metric is not a scientific law. Similar discoveries remain distinct immutable artifacts; N2 represents similarity with relationships and cluster membership rather than collapsing identities.

## Frozen N2 invariants

1. Synthesis requires at least two discoveries.
2. Every source discovery retains immutable identity.
3. Every discovery retains a Phase-M provenance graph identity.
4. Pair orientation is canonical.
5. One discovery pair has at most one synthesized relationship.
6. Cluster members must be known discoveries.
7. A cluster requires at least two members.
8. Independent discoveries are allowed and preserved.
9. Contradictions may be represented but never silently reconciled.
10. Cross-discovery synthesis is not automatically a scientific theory.
11. Equivalent scientific content produces equivalent SHA identities.

## Phase N roadmap

    N1  Scientific Theory & Explanatory Model Contracts
    N2  Cross-Discovery Knowledge Synthesis
    N3  Automated Theory Formation
    N4  Theory Competition, Consistency & Falsifiability
    N5  Novel Prediction Generation
    N6  Autonomous Falsification & Critical Experiment Strategy
    N7  Scientific Research Strategy Learning
    N8  Theory–Discovery Integration & Architecture Freeze

## Principle

Knowledge synthesis should connect discoveries without erasing their independence.
