from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from kernel.exceptions import ValidationError

from comparative_science import (
    CellMetricObservation,
    ComparativeStudyDefinition,
    ExperimentalMatrix,
)

from .contracts import ScientificCampaignDefinition
from .execution_contracts import ExecutionStatus
from .identity import campaign_sha256, sha256_json
from .observation_contracts import (
    ObservationAdaptationRecord,
    ObservationMetricValue,
)
from .run_graph import CampaignRunGraph
from .state_contracts import CampaignStateSnapshot


@dataclass(frozen=True, slots=True)
class CampaignObservationBatch:
    study_id: str
    study_sha256: str
    matrix_id: str
    matrix_sha256: str
    campaign_sha256: str
    graph_sha256: str
    state_sha256: str
    observations: tuple[CellMetricObservation, ...]
    provenance: tuple[ObservationAdaptationRecord, ...]

    @property
    def batch_sha256(self) -> str:
        return sha256_json(self.to_dict())

    def to_dict(self):
        return {
            "schema_version": "k5.0",
            "study_id": self.study_id,
            "study_sha256": self.study_sha256,
            "matrix_id": self.matrix_id,
            "matrix_sha256": self.matrix_sha256,
            "campaign_sha256": self.campaign_sha256,
            "graph_sha256": self.graph_sha256,
            "state_sha256": self.state_sha256,
            "observations": [
                item.to_dict()
                if hasattr(item, "to_dict")
                else item.__dict__
                for item in self.observations
            ],
            "provenance": [
                item.to_dict()
                for item in self.provenance
            ],
        }


class CampaignObservationAdapter:
    def adapt(
        self,
        *,
        campaign: ScientificCampaignDefinition,
        graph: CampaignRunGraph,
        state: CampaignStateSnapshot,
        study: ComparativeStudyDefinition,
        matrix: ExperimentalMatrix,
        metric_values_by_node: dict[
            str,
            Iterable[ObservationMetricValue],
        ],
    ) -> CampaignObservationBatch:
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
        if not isinstance(study, ComparativeStudyDefinition):
            raise ValidationError(
                "study must be ComparativeStudyDefinition."
            )
        if not isinstance(matrix, ExperimentalMatrix):
            raise ValidationError(
                "matrix must be ExperimentalMatrix."
            )

        expected_campaign_sha = campaign_sha256(campaign)

        if campaign.study.study_id != study.study_id:
            raise ValidationError(
                "K1/J1 study ID mismatch."
            )
        if campaign.study.study_sha256 != study.study_sha256:
            raise ValidationError(
                "K1/J1 study SHA mismatch."
            )

        if matrix.study_sha256 != study.study_sha256:
            raise ValidationError(
                "J2/J1 study provenance mismatch."
            )

        if graph.campaign_sha256 != expected_campaign_sha:
            raise ValidationError(
                "K2/K1 campaign SHA mismatch."
            )
        if state.campaign_sha256 != expected_campaign_sha:
            raise ValidationError(
                "K4/K1 campaign SHA mismatch."
            )
        if state.graph_sha256 != graph.graph_sha256:
            raise ValidationError(
                "K4/K2 graph SHA mismatch."
            )

        graph_nodes = {
            node.node_id: node
            for node in graph.nodes
        }
        successful = {
            outcome.node_id: outcome
            for outcome in state.outcomes
            if outcome.status == ExecutionStatus.SUCCEEDED
        }

        matrix_cells = self._index_matrix(matrix)

        observations = []
        provenance = []

        for node_id in sorted(
            metric_values_by_node,
            key=lambda item: (
                graph_nodes[item].ordinal
                if item in graph_nodes
                else 10**12,
                item,
            ),
        ):
            if node_id not in graph_nodes:
                raise ValidationError(
                    "metric evidence references unknown graph node."
                )
            if node_id not in successful:
                raise ValidationError(
                    "only validated successful nodes may be adapted."
                )

            node = graph_nodes[node_id]
            outcome = successful[node_id]

            if outcome.terminal_result_sha256 is None:
                raise ValidationError(
                    "successful outcome lacks terminal result SHA."
                )

            cell = self._resolve_cell(
                matrix_cells=matrix_cells,
                target_id=node.target_id,
                input_id=node.input_id,
            )

            metrics = tuple(metric_values_by_node[node_id])

            if not metrics:
                raise ValidationError(
                    "successful node requires at least one metric value."
                )

            if any(
                not isinstance(item, ObservationMetricValue)
                for item in metrics
            ):
                raise ValidationError(
                    "metric evidence must contain ObservationMetricValue values."
                )

            for metric in sorted(
                metrics,
                key=lambda item: item.metric_id,
            ):
                observation_id = (
                    "OBS-"
                    + sha256_json(
                        {
                            "campaign_sha256": expected_campaign_sha,
                            "graph_sha256": graph.graph_sha256,
                            "state_sha256": state.state_sha256,
                            "node_id": node.node_id,
                            "run_id": node.run_id,
                            "cell_id": cell.cell_id,
                            "metric_id": metric.metric_id,
                            "value": metric.value,
                            "source_result_sha256":
                                outcome.terminal_result_sha256,
                        }
                    )[:20].upper()
                )

                observation = CellMetricObservation(
                    observation_id=observation_id,
                    study_id=study.study_id,
                    study_sha256=study.study_sha256,
                    matrix_id=matrix.matrix_id,
                    matrix_sha256=matrix.matrix_sha256,
                    cell_id=cell.cell_id,
                    target_id=node.target_id,
                    metric_id=metric.metric_id,
                    value=metric.value,
                    repetition=cell.repetition,
                    coordinate=cell.coordinate.to_dict(),
                )

                observations.append(observation)

                provenance.append(
                    ObservationAdaptationRecord(
                        observation_id=observation_id,
                        campaign_sha256=expected_campaign_sha,
                        graph_sha256=graph.graph_sha256,
                        state_sha256=state.state_sha256,
                        node_id=node.node_id,
                        run_id=node.run_id,
                        target_id=node.target_id,
                        input_id=node.input_id,
                        study_id=study.study_id,
                        study_sha256=study.study_sha256,
                        matrix_id=matrix.matrix_id,
                        matrix_sha256=matrix.matrix_sha256,
                        cell_id=cell.cell_id,
                        repetition=cell.repetition,
                        metric_id=metric.metric_id,
                        value=metric.value,
                        source_result_sha256=
                            outcome.terminal_result_sha256,
                        coordinate=cell.coordinate.to_dict(),
                    )
                )

        ordered = sorted(
            zip(observations, provenance),
            key=lambda pair: (
                pair[1].cell_id,
                pair[1].metric_id,
                pair[1].observation_id,
            ),
        )

        return CampaignObservationBatch(
            study_id=study.study_id,
            study_sha256=study.study_sha256,
            matrix_id=matrix.matrix_id,
            matrix_sha256=matrix.matrix_sha256,
            campaign_sha256=expected_campaign_sha,
            graph_sha256=graph.graph_sha256,
            state_sha256=state.state_sha256,
            observations=tuple(
                item[0]
                for item in ordered
            ),
            provenance=tuple(
                item[1]
                for item in ordered
            ),
        )

    @staticmethod
    def _index_matrix(matrix: ExperimentalMatrix):
        # J2 cells are indexed by target / coordinate / repetition.
        # Study inputs are carried as a complete input_keys bundle on
        # every cell; they are not independent matrix dimensions.
        result = {}

        for cell in matrix.cells:
            key = cell.target.target_id

            result.setdefault(
                key,
                [],
            ).append(cell)

        for key in result:
            result[key] = tuple(
                sorted(
                    result[key],
                    key=lambda cell: (
                        cell.repetition,
                        tuple(sorted(cell.coordinate.to_dict().items())),
                        cell.cell_id,
                    ),
                )
            )

        return result

    @staticmethod
    def _resolve_cell(
        *,
        matrix_cells,
        target_id: str,
        input_id: str,
    ):
        candidates = matrix_cells.get(
            target_id,
            (),
        )

        if not candidates:
            raise ValidationError(
                "no J2 matrix cell matches K2 target binding."
            )

        compatible = tuple(
            cell
            for cell in candidates
            if input_id
            in {
                input_key[1]
                for input_key in cell.input_keys
            }
        )

        if not compatible:
            raise ValidationError(
                "K2 input binding is not present in the J2 cell input bundle."
            )

        if len(compatible) != 1:
            raise ValidationError(
                "K5 requires an unambiguous J2 target/coordinate/repetition "
                "cell; explicit J2 cell binding is required when multiple "
                "compatible cells exist."
            )

        return compatible[0]
