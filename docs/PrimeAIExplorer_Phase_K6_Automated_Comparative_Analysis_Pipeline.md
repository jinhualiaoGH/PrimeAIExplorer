# PrimeAIExplorer Phase K6 — Automated Comparative Analysis Pipeline

K6 connects the canonical K5 observation batch to the frozen Phase J scientific-analysis stack.

The automated sequence is:

    K5 observations
      -> J3 comparative statistics
      -> J4 inference and uncertainty
      -> J5 behavioral ranking / Pareto analysis
      -> J6 pattern, anomaly, and regime discovery
      -> J7 hypothesis/evidence adapter
      -> deterministic K6 pipeline identity

K6 deliberately reuses the frozen J engines rather than reimplementing them. It validates K5/J1/J2 provenance before analysis and validates identity-bearing report links after analysis.

## J7 boundary

The historical repository evidence available while building K6 establishes the J7 files and its provenance behavior, but not a sufficiently precise public entrypoint signature for safe hard-coding. K6 therefore defines a strict `HypothesisEvidenceStage` protocol. A full K6 run requires that adapter. This preserves J7 immutability and avoids inventing a contract.

A controlled J6-only diagnostic mode exists only when `require_hypothesis_evidence_stage=False` is explicit.

## Final identity

`CampaignComparativeAnalysisResult.pipeline_sha256` binds the J1 study, J2 matrix, K1/K2/K4 identities carried by K5, the K5 observation-batch SHA, and the J3/J4/J5/J6/J7 report identities.

## Roadmap

K1 contracts -> K2 graph -> K3 execution -> K4 durable state -> K5 observations -> K6 automated analysis -> K7 observatory/release -> K8 architecture freeze.
