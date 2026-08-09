# PrimeAIExplorer Phase L5 — Evidence Feedback & Signal Update

## Purpose

L5 closes the first adaptive loop in Phase L.

L4 selects scientifically desirable campaign intentions from explicit decision
signals. Phase K executes those campaigns and produces scientific results and
evidence. L5 converts completed evidence back into updated L4 decision signals.

The loop becomes:

    L4 autonomous selection
        ↓
    L3 scheduling
        ↓
    Phase K execution
        ↓
    scientific result / evidence
        ↓
    L5 evidence feedback
        ↓
    updated CampaignDecisionSignal
        ↓
    L4 next selection cycle

## CampaignEvidenceSummary

L5 consumes one immutable summary per completed portfolio node.

Each summary binds:

- portfolio node ID,
- Phase K result SHA,
- evidence SHA,
- evidence disposition,
- confidence,
- realized information gain,
- remaining uncertainty,
- observed novelty,
- evidence strength,
- observed redundancy.

## FeedbackUpdatePolicy

The update policy controls how strongly new evidence replaces the previous
decision signal.

Retention values range from 0 to 1.

A value of 1 means the observed evidence completely determines the new signal
component.

A value of 0 preserves the previous signal component.

Intermediate values produce deterministic blending.

## Signal update semantics

For a completed node:

    expected_information_gain
        ← blend(previous, realized_information_gain)

    uncertainty_reduction
        ← blend(previous, 1 - uncertainty_remaining)

    novelty_value
        ← blend(previous, novelty_observed)

    evidence_value
        ← blend(previous, evidence_strength)

    redundancy_penalty
        ← blend(previous, redundancy_observed)

Nodes without new evidence retain their prior signal unchanged.

## Completed-node provenance

The L5 feedback result exposes the portfolio node IDs for which evidence was
received.

Those IDs can be supplied directly to L4 `completed_node_ids`, allowing
dependency-blocked campaign intentions to become scientifically eligible in the
next selection cycle.

## Auditability

L5 records, for every evidence-updated node:

- previous signal SHA,
- evidence-summary SHA,
- updated signal SHA.

It also binds:

- L1 program SHA,
- L2 portfolio SHA,
- L5 policy SHA,
- completed node IDs,
- deterministic `feedback_sha256`.

## Architectural principle

Evidence may change future decisions.

Evidence must not silently mutate the historical research program, portfolio,
or previous decision record.

Every adaptive transition is represented by a new immutable feedback identity.

## Phase L architecture

    L1 Research Program & Objectives
       ↓
    L2 Immutable Campaign Portfolio
       ↓
    L4 Autonomous Campaign Selection
       ↓
    L3 Budget-Aware Scheduling
       ↓
    Phase K Scientific Campaign Execution
       ↓
    L5 Evidence Feedback & Signal Update
       └──────────────→ L4 next decision cycle
