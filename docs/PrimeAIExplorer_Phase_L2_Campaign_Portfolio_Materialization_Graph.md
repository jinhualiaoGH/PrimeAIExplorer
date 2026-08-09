# PrimeAIExplorer Phase L2 — Campaign Portfolio Materialization & Dependency Graph

L2 transforms the immutable L1 `ResearchProgramDefinition` into a deterministic
portfolio structure for later scheduling.

Core flow:

    ResearchProgramDefinition
        ↓
    ResearchPortfolioPlanner
        ↓
    ResearchPortfolioPlan
        ↓
    CampaignPortfolioMaterializer
        ↓
    CampaignPortfolioGraph

The graph contains deterministic campaign-intention nodes, objective/template
bindings, explicit dependencies, topological execution waves, estimated run
counts, and `portfolio_sha256`.

The planner validates L1 program-level `max_campaigns` and `max_total_runs`
before materialization. Dependencies reject unknown endpoints, self references,
and cycles.

Default planning creates the Cartesian product of all objectives and allowed
campaign templates. Later Phase L policies may supply explicit subsets.

Scientific principle:

    planning defines portfolio structure;
    scheduling does not invent scientific structure.

Phase L roadmap:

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
