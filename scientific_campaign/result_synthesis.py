from __future__ import annotations

from kernel.exceptions import ValidationError

from .analysis_contracts import CampaignComparativeAnalysisResult
from .contracts import ScientificCampaignDefinition
from .execution_contracts import ExecutionStatus
from .identity import campaign_sha256
from .observation_adapter import CampaignObservationBatch
from .result_contracts import ScientificCampaignResult
from .result_validation import validate_k7_result_chain
from .run_graph import CampaignRunGraph
from .state_contracts import CampaignStateSnapshot


class ScientificCampaignResultSynthesizer:
    def synthesize(
        self,
        *,
        campaign: ScientificCampaignDefinition,
        graph: CampaignRunGraph,
        state: CampaignStateSnapshot,
        observation_batch: CampaignObservationBatch,
        analysis_result: CampaignComparativeAnalysisResult,
    ) -> ScientificCampaignResult:
        if not isinstance(campaign, ScientificCampaignDefinition):
            raise ValidationError(
                "campaign must be ScientificCampaignDefinition."
            )
        if not isinstance(graph, CampaignRunGraph):
            raise ValidationError(
                "graph must be CampaignRunGraph."
            )
        if not isinstance(state, CampaignStateSnapshot):
            raise ValidationError(
                "state must be CampaignStateSnapshot."
            )
        if not isinstance(observation_batch, CampaignObservationBatch):
            raise ValidationError(
                "observation_batch must be CampaignObservationBatch."
            )
        if not isinstance(
            analysis_result,
            CampaignComparativeAnalysisResult,
        ):
            raise ValidationError(
                "analysis_result must be CampaignComparativeAnalysisResult."
            )

        validate_k7_result_chain(
            campaign=campaign,
            graph=graph,
            state=state,
            observation_batch=observation_batch,
            analysis_result=analysis_result,
        )

        counts = {
            ExecutionStatus.SUCCEEDED: 0,
            ExecutionStatus.FAILED: 0,
            ExecutionStatus.BLOCKED: 0,
            ExecutionStatus.SKIPPED: 0,
        }

        state_node_ids = set()

        for outcome in state.outcomes:
            counts[outcome.status] += 1
            state_node_ids.add(outcome.node_id)

        graph_node_ids = {
            node.node_id
            for node in graph.nodes
        }

        missing = graph_node_ids - state_node_ids

        if missing:
            raise ValidationError(
                "K7 requires terminal K4 state for every K2 graph node."
            )

        extra = state_node_ids - graph_node_ids

        if extra:
            raise ValidationError(
                "K7 state contains nodes not present in K2 graph."
            )

        return ScientificCampaignResult(
            campaign_id=campaign.campaign_id,
            campaign_sha256=campaign_sha256(campaign),
            graph_sha256=graph.graph_sha256,
            state_sha256=state.state_sha256,
            study_id=analysis_result.study_id,
            study_sha256=analysis_result.study_sha256,
            matrix_id=analysis_result.matrix_id,
            matrix_sha256=analysis_result.matrix_sha256,
            observation_batch_sha256=(
                analysis_result.observation_batch_sha256
            ),
            analysis_pipeline_sha256=(
                analysis_result.pipeline_sha256
            ),
            statistics_report_sha256=(
                analysis_result.statistics_report_sha256
            ),
            inference_report_sha256=(
                analysis_result.inference_report_sha256
            ),
            ranking_report_sha256=(
                analysis_result.ranking_report_sha256
            ),
            discovery_report_sha256=(
                analysis_result.discovery_report_sha256
            ),
            hypothesis_evidence_sha256=(
                analysis_result.hypothesis_evidence_sha256
            ),
            node_count=len(graph.nodes),
            successful_node_count=counts[
                ExecutionStatus.SUCCEEDED
            ],
            failed_node_count=counts[
                ExecutionStatus.FAILED
            ],
            blocked_node_count=counts[
                ExecutionStatus.BLOCKED
            ],
            skipped_node_count=counts[
                ExecutionStatus.SKIPPED
            ],
            observation_count=len(
                observation_batch.observations
            ),
            provenance_record_count=len(
                observation_batch.provenance
            ),
        )
