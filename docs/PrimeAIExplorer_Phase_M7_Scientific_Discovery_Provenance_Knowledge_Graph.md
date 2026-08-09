# PrimeAIExplorer Phase M7 — Scientific Discovery Provenance & Knowledge Graph

## Purpose

M7 turns the complete M1–M6 scientific-discovery lineage into a persistent,
queryable provenance graph.

M7 answers:

    Where did this scientific result come from?
    Which observations produced it?
    Which candidate and ranking promoted it?
    Which hypotheses competed?
    Which experiment tested them?
    Which execution produced the evidence?
    Which evidence changed the hypothesis state?

## Architectural position

    M1 observations / candidates
        ↓
    M2 extraction
        ↓
    M3 ranking
        ↓
    M4 hypotheses / competition
        ↓
    M5 experiment design
        ↓
    M6 execution / evidence / evolution
        ↓
    M7 scientific provenance graph

## Core graph contracts

### ScientificLineageNode

Represents one immutable scientific artifact identity.

Supported artifact kinds include:

- observation,
- candidate batch,
- candidate,
- ranking,
- hypothesis generation,
- hypothesis,
- competition,
- experiment design,
- execution plan,
- execution result,
- evidence,
- hypothesis evolution.

Every node binds the artifact SHA-256.

### ScientificLineageEdge

Represents one directed scientific lineage relationship.

Relations include:

- derived from,
- ranks,
- generates,
- competes with,
- designs test for,
- executes,
- produces,
- supports,
- updates.

### ScientificDiscoveryProvenanceGraph

Binds:

- research program identity,
- canonical scientific nodes,
- canonical scientific edges.

The graph must be acyclic.

Unknown edge endpoints are rejected.

Equivalent graph content produces the same `graph_sha256` regardless of
incoming node or edge ordering.

## Query layer

`ScientificDiscoveryProvenanceQueryEngine` supports:

- ancestors,
- descendants.

This allows PrimeAIExplorer to ask questions such as:

    Which observations ultimately produced this evolved hypothesis?

or:

    What downstream hypotheses, experiments, and evidence came from this
    discovery candidate?

Query results are themselves hash-addressable.

## Scientific integrity

M7 never rewrites the scientific objects created by M1–M6.

It records immutable references to their SHA identities.

The provenance graph therefore acts as an index over scientific history rather
than a replacement for the underlying contracts.

## Acyclicity

The frozen M7 graph is a scientific lineage DAG.

Cycles are rejected because scientific provenance must retain a well-defined
derivation direction.

Future autonomous iteration may create a new graph generation whose nodes
reference earlier graph artifacts, but the lineage inside one graph remains
acyclic.

## Phase M roadmap

    M1  Discovery Candidate Contracts
    M2  Candidate Extraction & Synthesis
    M3  Candidate Evaluation & Ranking
    M4  Hypothesis Generation & Competition
    M5  Discriminating Experiment Design
    M6  Execution, Evidence & Hypothesis Evolution
    M7  Scientific Discovery Provenance & Knowledge Graph
    M8  Autonomous Scientific Discovery Integration & Freeze

## Principle

An autonomous discovery is only scientifically useful if its entire reasoning
and evidence lineage can be reconstructed.

M7 makes every discovery answerable to the question:

    "Show me exactly how you got here."
