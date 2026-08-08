from .architecture import PhaseJArchitectureContract
from .freeze import (
    PhaseJFreezeManifest,
    build_phase_j_freeze_manifest,
)
from .observatory import (
    ComparativeScienceObservatory,
    ComparativeScienceObservatorySnapshot,
)
from .observatory_export import (
    export_snapshot_json,
    snapshot_json_bytes,
)
from .workflow import (
    PhaseJWorkflowRecord,
    PhaseJWorkflowValidator,
)
from .evidence import assess_evidence
from .hypothesis_builder import (
    evidence_from_discovery,
    hypotheses_from_discovery,
)
from .hypothesis_contracts import (
    EvidenceAssessment,
    EvidencePolarity,
    EvidenceRecord,
    HypothesisKind,
    HypothesisStatus,
    ScientificHypothesis,
)
from .hypothesis_engine import (
    HypothesisEvidenceBundle,
    ScientificEvidenceReport,
    ScientificHypothesisEngine,
)
from .discovery_contracts import (
    AnomalyRecord,
    BehavioralCluster,
    BehavioralFeatureVector,
    DiscoveryPolicy,
    RegimeTransition,
)
from .discovery_engine import (
    BehavioralDiscoveryEngine,
    BehavioralDiscoveryReport,
)
from .discovery_math import (
    build_behavioral_clusters,
    euclidean_distance,
    normalize_feature_vectors,
    score_anomalies,
)
from .regime import detect_regime_transitions
from .pareto import (
    DominanceRelation,
    ParetoFront,
    build_pareto_front,
    dominance_relation,
)
from .ranking_contracts import (
    MetricRankEntry,
    MetricRanking,
    RankingMethod,
    RankingPolicy,
)
from .ranking_engine import (
    BehavioralRankingEngine,
    BehavioralRankingReport,
    ModelRankingProfile,
)
from .effects import (
    EffectSize,
    classify_standardized_effect,
    cohens_d,
    paired_standardized_mean_difference,
)
from .hypothesis import (
    HypothesisTestResult,
    holm_bonferroni,
    paired_z_approximation,
    welch_z_approximation,
)
from .inference_engine import (
    InferenceReport,
    PairwiseInference,
    StatisticalInferenceEngine,
    TargetMetricInference,
)
from .uncertainty import (
    BootstrapSummary,
    ConfidenceInterval,
    bootstrap_mean,
    deterministic_seed,
)
from .comparisons import (
    PairwiseMetricComparison,
    PairwiseOutcome,
    compare_means,
)
from .observations import CellMetricObservation
from .statistics import (
    DescriptiveSummary,
    TargetMetricSummary,
    summarize,
)
from .statistics_engine import (
    ComparativeStatisticsEngine,
    ComparativeStatisticsReport,
)
from .cohorts import (
    ModelCohort,
    cohort_from_targets,
)
from .matrix import (
    ComparisonPair,
    ExperimentalCell,
    ExperimentalMatrix,
    ExperimentalMatrixBuilder,
    MatrixCoordinate,
)
from .matrix_manifest import ExperimentalMatrixManifest
from .contracts import (
    ComparisonMode,
    ComparisonPolicy,
    ComparativeStudyDefinition,
    MetricDirection,
    ModelTargetRef,
    ReplicationPolicy,
    StudyAxis,
    StudyInputRef,
    StudyMetricSpec,
)
from .identity import (
    canonical_json,
    canonical_metadata,
    sha256_json,
)
from .registry import ComparativeStudyRegistry

__all__ = [
                                                                                                                                                                                                                                                                                                                        "snapshot_json_bytes",
"export_snapshot_json",
"build_phase_j_freeze_manifest",
"PhaseJWorkflowValidator",
"PhaseJWorkflowRecord",
"PhaseJFreezeManifest",
"PhaseJArchitectureContract",
"ComparativeScienceObservatorySnapshot",
"ComparativeScienceObservatory",
"hypotheses_from_discovery",
"evidence_from_discovery",
"assess_evidence",
"ScientificHypothesisEngine",
"ScientificHypothesis",
"ScientificEvidenceReport",
"HypothesisStatus",
"HypothesisKind",
"HypothesisEvidenceBundle",
"EvidenceRecord",
"EvidencePolarity",
"EvidenceAssessment",
"score_anomalies",
"normalize_feature_vectors",
"euclidean_distance",
"detect_regime_transitions",
"build_behavioral_clusters",
"RegimeTransition",
"DiscoveryPolicy",
"BehavioralFeatureVector",
"BehavioralDiscoveryReport",
"BehavioralDiscoveryEngine",
"BehavioralCluster",
"AnomalyRecord",
"dominance_relation",
"build_pareto_front",
"RankingPolicy",
"RankingMethod",
"ParetoFront",
"ModelRankingProfile",
"MetricRanking",
"MetricRankEntry",
"DominanceRelation",
"BehavioralRankingReport",
"BehavioralRankingEngine",
"welch_z_approximation",
"paired_z_approximation",
"paired_standardized_mean_difference",
"holm_bonferroni",
"deterministic_seed",
"cohens_d",
"classify_standardized_effect",
"bootstrap_mean",
"TargetMetricInference",
"StatisticalInferenceEngine",
"PairwiseInference",
"InferenceReport",
"HypothesisTestResult",
"EffectSize",
"ConfidenceInterval",
"BootstrapSummary",
"summarize",
"compare_means",
"TargetMetricSummary",
"PairwiseOutcome",
"PairwiseMetricComparison",
"DescriptiveSummary",
"ComparativeStatisticsReport",
"ComparativeStatisticsEngine",
"CellMetricObservation",
"cohort_from_targets",
"ModelCohort",
"MatrixCoordinate",
"ExperimentalMatrixManifest",
"ExperimentalMatrixBuilder",
"ExperimentalMatrix",
"ExperimentalCell",
"ComparisonPair",
"ComparisonMode",
    "ComparisonPolicy",
    "ComparativeStudyDefinition",
    "ComparativeStudyRegistry",
    "MetricDirection",
    "ModelTargetRef",
    "ReplicationPolicy",
    "StudyAxis",
    "StudyInputRef",
    "StudyMetricSpec",
    "canonical_json",
    "canonical_metadata",
    "sha256_json",
]
