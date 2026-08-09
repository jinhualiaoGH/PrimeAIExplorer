# PrimeAIExplorer Phase K1 — Scientific Campaign Orchestration Contracts

## Purpose

Phase K begins the transition from a comparative-science architecture into automated scientific experimentation.

K1 does not duplicate earlier subsystems. It orchestrates them:

- Phase H: campaign execution and result materialization.
- Phase I: durable persistence, checkpoints, reproducibility, releases, and catalogs.
- Phase J: comparative scientific analysis and observatory publication.
- Phase K: automated orchestration across those layers.

## K1 contracts

`ScientificCampaignDefinition` binds a frozen Phase J study to campaign inputs, provider/model targets, an execution budget, an execution policy, and an analysis policy.

Campaign identity is deterministic and SHA-256 based.

`ScientificCampaignPlanner` materializes the canonical Cartesian product `inputs × targets`. Input and target ordering is canonicalized, so logically identical campaigns produce identical run plans.

## Phase bridges

K1 explicitly records H→K, I→K, and J→K bridges. Later K phases should call those mature subsystems rather than reimplement them.

## Proposed Phase K roadmap

K1 Scientific Campaign Orchestration Contracts
K2 Campaign Materialization & Run Graph
K3 Automated Execution Coordinator
K4 Durable Campaign State & Resume Bridge
K5 Observation Adapter into Phase J
K6 Automated Comparative Analysis Pipeline
K7 Campaign Observatory & Scientific Release
K8 Phase K Integration / Automation Architecture Freeze
