# PrimeAIExplorer Phase L1 — Research Program & Objective Contracts

## Purpose

Phase L begins above the frozen Phase K scientific-campaign engine.

Phase K answers:

    How do we execute, preserve, observe, analyze, synthesize, publish,
    verify, and freeze a scientifically defined campaign?

Phase L asks:

    How do we manage a research program containing many campaigns,
    objectives, evidence gaps, budgets, and longitudinal decisions?

L1 establishes the immutable semantic contracts for that higher-level layer.

## Architectural boundary

    Phase K
    complete scientific campaign lifecycle
              ↓
    Phase L
    research-program operations
              ↓
    L1 Research Program & Objective Contracts

L1 does not execute campaigns and does not alter the frozen Phase K API.

## L1 contracts

### ResearchQuestion

A version-independent scientific question identified by `question_id`.

### SuccessCriterion

A measurable criterion with:

- metric identity,
- comparison direction,
- threshold,
- required/optional status.

### ResourceEnvelope

A program-level safety and resource boundary:

- maximum campaigns,
- maximum aggregate runs,
- maximum parallel campaigns,
- optional cost budget,
- optional wall-clock budget.

### CampaignTemplateRef

A stable reference to a campaign template that later L phases can materialize
into concrete Phase K campaigns.

### ResearchObjective

A canonical objective combining:

- research questions,
- success criteria,
- priority,
- confidence target,
- metadata.

Its deterministic identity is `objective_sha256`.

### ResearchProgramDefinition

The top-level L1 contract combining:

- objectives,
- allowed campaign templates,
- program resource envelope,
- metadata.

Its deterministic identity is `program_sha256`.

## Canonicalization

Scientifically unordered collections are canonicalized before hashing:

- questions by question ID,
- success criteria by criterion ID,
- objectives by objective ID,
- campaign templates by template ID/version,
- metadata by key.

Logically identical research programs therefore receive identical identities
regardless of caller container ordering.

## Phase L roadmap

    L1 Research Program & Objective Contracts
       ↓
    L2 Campaign Portfolio Materialization & Dependency Graph
       ↓
    L3 Budget-Aware Portfolio Scheduler
       ↓
    L4 Autonomous Campaign Selection & Decision Policy
       ↓
    L5 Longitudinal Research Ledger & Program Memory
       ↓
    L6 Evidence Feedback & Next-Experiment Planning
       ↓
    L7 Research Program Synthesis & Publication
       ↓
    L8 Phase L Integration & Architecture Freeze

## Scientific principle

Phase L must orchestrate science without silently redefining it.

The frozen Phase K scientific identities remain the execution and evidence
substrate. Phase L adds program-level intent, resource governance, sequencing,
memory, and decision logic above that substrate.
