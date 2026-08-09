from kernel.exceptions import ValidationError
from comparative_science import BehavioralDiscoveryEngine,BehavioralRankingEngine,ComparativeStatisticsEngine,ComparativeStudyDefinition,ExperimentalMatrix,StatisticalInferenceEngine
from .analysis_contracts import CampaignComparativeAnalysisResult,ComparativeAnalysisPolicy
from .analysis_validation import validate_k6_input_provenance,validate_k6_report_chain
from .analysis_identity import canonical_observation_batch_sha256
from .observation_adapter import CampaignObservationBatch

class AutomatedComparativeAnalysisPipeline:
    def run(self,*,study:ComparativeStudyDefinition,matrix:ExperimentalMatrix,observation_batch:CampaignObservationBatch,policy:ComparativeAnalysisPolicy|None=None,hypothesis_evidence_stage=None):
        policy=ComparativeAnalysisPolicy() if policy is None else policy
        if not isinstance(policy,ComparativeAnalysisPolicy): raise ValidationError('policy must be ComparativeAnalysisPolicy.')
        validate_k6_input_provenance(study=study,matrix=matrix,observation_batch=observation_batch)
        observations=tuple(sorted(observation_batch.observations,key=lambda x:(x.cell_id,x.metric_id,x.observation_id)))
        stats=ComparativeStatisticsEngine().build_report(study=study,matrix=matrix,observations=observations)
        inference=StatisticalInferenceEngine().build_report(study=study,matrix=matrix,observations=observations,bootstrap_resamples=policy.bootstrap_resamples)
        ranking=BehavioralRankingEngine().build_report(study=study,statistics_report=stats,inference_report=inference)
        discovery_engine=BehavioralDiscoveryEngine()
        if policy.discovery_policy is None:
            discovery=discovery_engine.build_report(study=study,matrix=matrix,observations=observations,statistics_report=stats,ranking_report=ranking)
        else:
            discovery=discovery_engine.build_report(study=study,matrix=matrix,observations=observations,statistics_report=stats,ranking_report=ranking,policy=policy.discovery_policy)
        validate_k6_report_chain(statistics_report=stats,inference_report=inference,ranking_report=ranking,discovery_report=discovery)
        evidence=None
        if hypothesis_evidence_stage is None:
            if policy.require_hypothesis_evidence_stage: raise ValidationError('K6 full pipeline requires a J7 hypothesis/evidence stage adapter.')
        else:
            if not hasattr(hypothesis_evidence_stage,'build'): raise ValidationError('hypothesis_evidence_stage must implement build.')
            evidence=hypothesis_evidence_stage.build(study=study,matrix=matrix,observations=observations,statistics_report=stats,inference_report=inference,ranking_report=ranking,discovery_report=discovery)
        return CampaignComparativeAnalysisResult(study_id=study.study_id,study_sha256=study.study_sha256,matrix_id=matrix.matrix_id,matrix_sha256=matrix.matrix_sha256,campaign_sha256=observation_batch.campaign_sha256,graph_sha256=observation_batch.graph_sha256,state_sha256=observation_batch.state_sha256,observation_batch_sha256=canonical_observation_batch_sha256(observation_batch),statistics_report=stats,inference_report=inference,ranking_report=ranking,discovery_report=discovery,hypothesis_evidence=evidence)
