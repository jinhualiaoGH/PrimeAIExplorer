from .theory_lifecycle_contracts import (
    TheoryLifecycleEvent,
    TheoryLifecycleEventKind,
    TheoryLifecyclePolicy,
    TheoryLifecycleRecord,
    TheoryLifecycleResult,
    TheoryLifecycleState,
    TheoryLifecycleTransition,
)
from .theory_lifecycle_engine import TheoryLifecycleEngine
from .theory_lifecycle_validation import (
    validate_n6_public_api,
    validate_theory_lifecycle_record,
)
from .theory_competition_contracts import (
    ConsistencyState,
    TheoryCompetitionDisposition,
    TheoryCompetitionPolicy,
    TheoryCompetitionResult,
    TheoryCompetitionScore,
    TheoryConsistencyAssessment,
)
from .theory_competition_engine import TheoryCompetitionEngine
from .theory_competition_validation import (
    validate_n4_public_api,
    validate_theory_competition_result,
)
from .theory_formation_contracts import (
    ExplanatoryClaim,
    ExplanatoryClaimKind,
    FormationStrategy,
    FormedTheoryCandidate,
    TheoryFormationPolicy,
    TheoryFormationResult,
    TheoryFormationTrace,
)
from .theory_formation_engine import TheoryFormationEngine
from .theory_formation_validation import (
    validate_n3_public_api,
    validate_theory_formation_result,
)
from .synthesis_contracts import (
    CrossDiscoveryKnowledgeSynthesis,
    CrossDiscoveryRelation,
    CrossDiscoveryRelationship,
    CrossDiscoverySynthesisPolicy,
    DiscoveryKnowledgeRef,
    SynthesisCluster,
    SynthesisClusterKind,
)
from .synthesis_engine import CrossDiscoverySynthesisEngine
from .synthesis_validation import (
    validate_cross_discovery_synthesis,
    validate_n2_public_api,
)
from .contracts import (
    EvidenceRelation,
    ExplanatoryModel,
    MechanismRelation,
    PredictionKind,
    ScientificTheory,
    TheoryAssumption,
    TheoryCandidateSet,
    TheoryEvidenceLink,
    TheoryMechanism,
    TheoryPrediction,
    TheoryProvenance,
    TheoryScope,
    TheoryStatus,
)
from .validation import (
    validate_n1_public_api,
    validate_scientific_theory,
    validate_theory_candidate_set,
)

__all__ = [
                                                                                                                                                                "validate_theory_lifecycle_record",
"validate_n6_public_api",
"TheoryLifecycleTransition",
"TheoryLifecycleState",
"TheoryLifecycleResult",
"TheoryLifecycleRecord",
"TheoryLifecyclePolicy",
"TheoryLifecycleEventKind",
"TheoryLifecycleEvent",
"TheoryLifecycleEngine",
"validate_theory_competition_result",
"validate_n4_public_api",
"TheoryConsistencyAssessment",
"TheoryCompetitionScore",
"TheoryCompetitionResult",
"TheoryCompetitionPolicy",
"TheoryCompetitionEngine",
"TheoryCompetitionDisposition",
"ConsistencyState",
"validate_theory_formation_result",
"validate_n3_public_api",
"TheoryFormationTrace",
"TheoryFormationResult",
"TheoryFormationPolicy",
"TheoryFormationEngine",
"FormedTheoryCandidate",
"FormationStrategy",
"ExplanatoryClaimKind",
"ExplanatoryClaim",
"validate_n2_public_api",
"validate_cross_discovery_synthesis",
"SynthesisClusterKind",
"SynthesisCluster",
"DiscoveryKnowledgeRef",
"CrossDiscoverySynthesisPolicy",
"CrossDiscoverySynthesisEngine",
"CrossDiscoveryRelationship",
"CrossDiscoveryRelation",
"CrossDiscoveryKnowledgeSynthesis",
"EvidenceRelation",
    "ExplanatoryModel",
    "MechanismRelation",
    "PredictionKind",
    "ScientificTheory",
    "TheoryAssumption",
    "TheoryCandidateSet",
    "TheoryEvidenceLink",
    "TheoryMechanism",
    "TheoryPrediction",
    "TheoryProvenance",
    "TheoryScope",
    "TheoryStatus",
    "validate_n1_public_api",
    "validate_scientific_theory",
    "validate_theory_candidate_set",
]

# Phase N5 - automated theory refinement and evolution
from .theory_refinement_contracts import (
    TheoryEvolutionRecord,
    TheoryRefinementDisposition,
    TheoryRefinementPolicy,
    TheoryRefinementReason,
    TheoryRefinementResult,
    TheoryRefinementTarget,
    TheoryRevisionCandidate,
)
from .theory_refinement_engine import TheoryRefinementEngine
from .theory_refinement_validation import (
    validate_theory_refinement_result,
)

# Phase N7 - Scientific Theory Portfolio & Population Dynamics
from .theory_population_contracts import (
    TheoryPopulationState,
    TheoryPortfolioEventKind,
    TheoryPortfolioPolicy,
    TheoryPortfolioMember,
    TheoryPortfolioEvent,
    TheoryPortfolioSnapshot,
    TheoryPortfolioMetrics,
    TheoryPortfolioSelectionResult,
)
from .theory_population_engine import TheoryPortfolioEngine
from .theory_population_validation import (
    validate_theory_portfolio_snapshot,
    validate_n7_public_api,
)

# Phase N8 - Autonomous Scientific Experiment Strategy
from .experiment_strategy_contracts import (
    ExperimentProposalState,
    ExperimentStrategyEventKind,
    ExperimentStrategyPolicy,
    ExperimentProposal,
    ExperimentStrategyEvent,
    ExperimentStrategySnapshot,
    ExperimentStrategyMetrics,
    ExperimentSelectionResult,
)
from .experiment_strategy_engine import ExperimentStrategyEngine
from .experiment_strategy_validation import (
    validate_experiment_strategy_snapshot,
    validate_n8_public_api,
)

# Phase N9 - Governed Scientific Experiment Execution & Evidence Return
from .experiment_execution_contracts import (
    ExperimentExecutionState,
    EvidenceReturnState,
    ExperimentExecutionEventKind,
    ExperimentExecutionPolicy,
    ExecutionPlan,
    ObservationRecord,
    EvidenceReturnEnvelope,
    ExperimentExecutionEvent,
    ExperimentExecutionRecord,
    ExperimentExecutionMetrics,
)
from .experiment_execution_engine import ExperimentExecutionEngine
from .experiment_execution_validation import (
    validate_experiment_execution_record,
    validate_n9_public_api,
)

# Phase N10 - Autonomous Scientific Campaign Orchestration & Evidence Feedback
from .campaign_orchestration_contracts import (
    ScientificCampaignState,
    CampaignExperimentState,
    EvidenceFeedbackRoute,
    ScientificCampaignEventKind,
    ScientificCampaignPolicy,
    CampaignExperiment,
    EvidenceFeedbackRecord,
    ScientificCampaignEvent,
    ScientificCampaignRecord,
    ScientificCampaignMetrics,
    CampaignAdvanceResult,
)
from .campaign_orchestration_engine import ScientificCampaignEngine
from .campaign_orchestration_validation import (
    validate_scientific_campaign_record,
    validate_n10_public_api,
)

# Phase N11 - Cross-Campaign Scientific Memory & Meta-Learning
from .scientific_memory_contracts import (
    ScientificMemoryState,
    MetaLearningSignalKind,
    ScientificMemoryEventKind,
    ScientificMemoryPolicy,
    CampaignMemoryRecord,
    MetaLearningSignal,
    ScientificMemoryEvent,
    ScientificMemorySnapshot,
    ScientificMemoryMetrics,
    MetaStrategyRecommendation,
)
from .scientific_memory_engine import ScientificMemoryEngine
from .scientific_memory_validation import (
    validate_scientific_memory_snapshot,
    validate_n11_public_api,
)

# Phase N12 - Long-Horizon Scientific Program Planning & Research Priority Adaptation
from .scientific_program_contracts import (
    ResearchPriorityState,
    ScientificProgramState,
    ScientificProgramEventKind,
    ScientificProgramPolicy,
    ResearchPriority,
    ScientificProgramEvent,
    ScientificProgramRecord,
    ScientificProgramMetrics,
    PriorityAdaptationResult,
)
from .scientific_program_engine import ScientificProgramEngine
from .scientific_program_validation import (
    validate_scientific_program_record,
    validate_n12_public_api,
)

# Phase N13 - Multi-Program Scientific Portfolio Governance & Mission-Level Planning
from .scientific_mission_contracts import (
    ProgramPortfolioState,
    ScientificMissionState,
    ScientificMissionEventKind,
    ScientificMissionPolicy,
    ScientificProgramPortfolioEntry,
    ScientificMissionEvent,
    ScientificMissionRecord,
    ScientificMissionMetrics,
    MissionPortfolioAdaptationResult,
)
from .scientific_mission_engine import ScientificMissionEngine
from .scientific_mission_validation import (
    validate_scientific_mission_record,
    validate_n13_public_api,
)

# Phase N13 - __all__ public export contract
_n13_public_exports = (
    "ProgramPortfolioState",
    "ScientificMissionState",
    "ScientificMissionEventKind",
    "ScientificMissionPolicy",
    "ScientificProgramPortfolioEntry",
    "ScientificMissionEvent",
    "ScientificMissionRecord",
    "ScientificMissionMetrics",
    "MissionPortfolioAdaptationResult",
    "ScientificMissionEngine",
    "validate_scientific_mission_record",
    "validate_n13_public_api",
)

if isinstance(__all__, tuple):
    __all__ = tuple(
        dict.fromkeys(
            (*__all__, *_n13_public_exports)
        )
    )
else:
    for _name in _n13_public_exports:
        if _name not in __all__:
            __all__.append(_name)

globals().pop("_name", None)
del _n13_public_exports

# Phase N14 - Multi-Mission Scientific Governance & Institution-Level Resource Allocation
from .scientific_institution_contracts import (
    MissionPortfolioState,
    ScientificInstitutionState,
    ScientificInstitutionEventKind,
    ScientificInstitutionPolicy,
    ScientificMissionPortfolioEntry,
    ScientificInstitutionEvent,
    ScientificInstitutionRecord,
    ScientificInstitutionMetrics,
    InstitutionPortfolioAdaptationResult,
)
from .scientific_institution_engine import ScientificInstitutionEngine
from .scientific_institution_validation import (
    validate_scientific_institution_record,
    validate_n14_public_api,
)

_n14_public_exports = (
    "MissionPortfolioState",
    "ScientificInstitutionState",
    "ScientificInstitutionEventKind",
    "ScientificInstitutionPolicy",
    "ScientificMissionPortfolioEntry",
    "ScientificInstitutionEvent",
    "ScientificInstitutionRecord",
    "ScientificInstitutionMetrics",
    "InstitutionPortfolioAdaptationResult",
    "ScientificInstitutionEngine",
    "validate_scientific_institution_record",
    "validate_n14_public_api",
)

if "__all__" in globals():
    if isinstance(__all__, tuple):
        __all__ = tuple(
            dict.fromkeys(
                (*__all__, *_n14_public_exports)
            )
        )
    else:
        for _n14_name in _n14_public_exports:
            if _n14_name not in __all__:
                __all__.append(_n14_name)

globals().pop("_n14_name", None)
del _n14_public_exports

# Phase N15 - Autonomous Scientific Institution Strategy & Long-Horizon Institutional Adaptation
from .institutional_strategy_contracts import (
    InstitutionalStrategyState,
    StrategicObjectiveState,
    InstitutionalAdaptationKind,
    InstitutionalStrategyEventKind,
    InstitutionalStrategyPolicy,
    StrategicObjective,
    InstitutionalAdaptationProposal,
    InstitutionalStrategyEvent,
    InstitutionalStrategyRecord,
    InstitutionalStrategyMetrics,
    InstitutionalObjectiveAdaptationResult,
)
from .institutional_strategy_engine import InstitutionalStrategyEngine
from .institutional_strategy_validation import (
    validate_institutional_strategy_record,
    validate_n15_public_api,
)

_n15_public_exports = (
    "InstitutionalStrategyState",
    "StrategicObjectiveState",
    "InstitutionalAdaptationKind",
    "InstitutionalStrategyEventKind",
    "InstitutionalStrategyPolicy",
    "StrategicObjective",
    "InstitutionalAdaptationProposal",
    "InstitutionalStrategyEvent",
    "InstitutionalStrategyRecord",
    "InstitutionalStrategyMetrics",
    "InstitutionalObjectiveAdaptationResult",
    "InstitutionalStrategyEngine",
    "validate_institutional_strategy_record",
    "validate_n15_public_api",
)

if "__all__" in globals():
    if isinstance(__all__, tuple):
        __all__ = tuple(dict.fromkeys((*__all__, *_n15_public_exports)))
    else:
        for _n15_name in _n15_public_exports:
            if _n15_name not in __all__:
                __all__.append(_n15_name)

globals().pop("_n15_name", None)
del _n15_public_exports

# Phase N16 - Federated Scientific Institution Governance & Cross-Institution Resource Coordination
from .scientific_federation_contracts import (
    FederationState,
    InstitutionMembershipState,
    FederationEventKind,
    FederationPolicy,
    FederatedInstitution,
    FederationEvent,
    ScientificFederationRecord,
    FederationMetrics,
    FederationAdaptationResult,
)
from .scientific_federation_engine import ScientificFederationEngine
from .scientific_federation_validation import (
    validate_scientific_federation_record,
    validate_n16_public_api,
)

_n16_public_exports = (
    "FederationState",
    "InstitutionMembershipState",
    "FederationEventKind",
    "FederationPolicy",
    "FederatedInstitution",
    "FederationEvent",
    "ScientificFederationRecord",
    "FederationMetrics",
    "FederationAdaptationResult",
    "ScientificFederationEngine",
    "validate_scientific_federation_record",
    "validate_n16_public_api",
)

if "__all__" in globals():
    if isinstance(__all__, tuple):
        __all__ = tuple(
            dict.fromkeys(
                (*__all__, *_n16_public_exports)
            )
        )
    else:
        for _n16_name in _n16_public_exports:
            if _n16_name not in __all__:
                __all__.append(_n16_name)

globals().pop("_n16_name", None)
del _n16_public_exports

# Phase N17 - Federated Scientific Strategy & Cross-Institution Long-Horizon Adaptation
from .federated_strategy_contracts import (
    FederatedStrategyState,
    FederatedObjectiveState,
    FederatedAdaptationKind,
    FederatedStrategyEventKind,
    FederatedStrategyPolicy,
    FederatedStrategicObjective,
    FederatedAdaptationProposal,
    FederatedStrategyEvent,
    FederatedStrategyRecord,
    FederatedStrategyMetrics,
    FederatedObjectiveAdaptationResult,
)
from .federated_strategy_engine import FederatedStrategyEngine
from .federated_strategy_validation import (
    validate_federated_strategy_record,
    validate_n17_public_api,
)

_n17_public_exports = (
    "FederatedStrategyState",
    "FederatedObjectiveState",
    "FederatedAdaptationKind",
    "FederatedStrategyEventKind",
    "FederatedStrategyPolicy",
    "FederatedStrategicObjective",
    "FederatedAdaptationProposal",
    "FederatedStrategyEvent",
    "FederatedStrategyRecord",
    "FederatedStrategyMetrics",
    "FederatedObjectiveAdaptationResult",
    "FederatedStrategyEngine",
    "validate_federated_strategy_record",
    "validate_n17_public_api",
)

if "__all__" in globals():
    if isinstance(__all__, tuple):
        __all__ = tuple(
            dict.fromkeys(
                (*__all__, *_n17_public_exports)
            )
        )
    else:
        for _n17_name in _n17_public_exports:
            if _n17_name not in __all__:
                __all__.append(_n17_name)

globals().pop("_n17_name", None)
del _n17_public_exports

# Phase N18 - Multi-Federation Scientific Governance & Global Research Portfolio Coordination
from .global_research_portfolio_contracts import (
    GlobalPortfolioState,
    FederationPortfolioState,
    GlobalPortfolioEventKind,
    GlobalPortfolioPolicy,
    ScientificFederationPortfolioEntry,
    GlobalPortfolioEvent,
    GlobalResearchPortfolioRecord,
    GlobalPortfolioMetrics,
    GlobalPortfolioAdaptationResult,
)
from .global_research_portfolio_engine import GlobalResearchPortfolioEngine
from .global_research_portfolio_validation import (
    validate_global_research_portfolio_record,
    validate_n18_public_api,
)

_n18_public_exports = (
    "GlobalPortfolioState",
    "FederationPortfolioState",
    "GlobalPortfolioEventKind",
    "GlobalPortfolioPolicy",
    "ScientificFederationPortfolioEntry",
    "GlobalPortfolioEvent",
    "GlobalResearchPortfolioRecord",
    "GlobalPortfolioMetrics",
    "GlobalPortfolioAdaptationResult",
    "GlobalResearchPortfolioEngine",
    "validate_global_research_portfolio_record",
    "validate_n18_public_api",
)

if "__all__" in globals():
    if isinstance(__all__, tuple):
        __all__ = tuple(
            dict.fromkeys(
                (*__all__, *_n18_public_exports)
            )
        )
    else:
        for _n18_name in _n18_public_exports:
            if _n18_name not in __all__:
                __all__.append(_n18_name)

globals().pop("_n18_name", None)
del _n18_public_exports

# Phase N19 - Global Scientific Strategy & Long-Horizon Research Ecosystem Adaptation
from .global_scientific_strategy_contracts import (
    GlobalStrategyState,
    EcosystemObjectiveState,
    EcosystemAdaptationKind,
    GlobalStrategyEventKind,
    GlobalStrategyPolicy,
    EcosystemStrategicObjective,
    EcosystemAdaptationProposal,
    GlobalStrategyEvent,
    GlobalScientificStrategyRecord,
    GlobalStrategyMetrics,
    EcosystemObjectiveAdaptationResult,
)
from .global_scientific_strategy_engine import GlobalScientificStrategyEngine
from .global_scientific_strategy_validation import (
    validate_global_scientific_strategy_record,
    validate_n19_public_api,
)

_n19_public_exports = (
    "GlobalStrategyState",
    "EcosystemObjectiveState",
    "EcosystemAdaptationKind",
    "GlobalStrategyEventKind",
    "GlobalStrategyPolicy",
    "EcosystemStrategicObjective",
    "EcosystemAdaptationProposal",
    "GlobalStrategyEvent",
    "GlobalScientificStrategyRecord",
    "GlobalStrategyMetrics",
    "EcosystemObjectiveAdaptationResult",
    "GlobalScientificStrategyEngine",
    "validate_global_scientific_strategy_record",
    "validate_n19_public_api",
)

if "__all__" in globals():
    if isinstance(__all__, tuple):
        __all__ = tuple(
            dict.fromkeys(
                (*__all__, *_n19_public_exports)
            )
        )
    else:
        for _n19_name in _n19_public_exports:
            if _n19_name not in __all__:
                __all__.append(_n19_name)

globals().pop("_n19_name", None)
del _n19_public_exports

# Phase N20 - Autonomous Scientific Discovery Loop Integration & Closed-Loop Scientific Orchestration
from .discovery_loop_contracts import (
    DiscoveryLoopState,
    DiscoveryStage,
    LoopDecisionKind,
    DiscoveryLoopEventKind,
    DiscoveryLoopPolicy,
    DiscoveryStageRecord,
    LoopDecision,
    DiscoveryLoopEvent,
    DiscoveryLoopRecord,
    DiscoveryLoopMetrics,
    DiscoveryLoopClosure,
)
from .discovery_loop_engine import AutonomousDiscoveryLoopEngine
from .discovery_loop_validation import (
    validate_discovery_loop_record,
    validate_n20_public_api,
)

_n20_public_exports = (
    "DiscoveryLoopState",
    "DiscoveryStage",
    "LoopDecisionKind",
    "DiscoveryLoopEventKind",
    "DiscoveryLoopPolicy",
    "DiscoveryStageRecord",
    "LoopDecision",
    "DiscoveryLoopEvent",
    "DiscoveryLoopRecord",
    "DiscoveryLoopMetrics",
    "DiscoveryLoopClosure",
    "AutonomousDiscoveryLoopEngine",
    "validate_discovery_loop_record",
    "validate_n20_public_api",
)

if "__all__" in globals():
    if isinstance(__all__, tuple):
        __all__ = tuple(
            dict.fromkeys(
                (*__all__, *_n20_public_exports)
            )
        )
    else:
        for _n20_name in _n20_public_exports:
            if _n20_name not in __all__:
                __all__.append(_n20_name)

globals().pop("_n20_name", None)
del _n20_public_exports
