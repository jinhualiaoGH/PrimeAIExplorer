from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from kernel.exceptions import ValidationError

from .identity import sha256_json


def _text(name: str, value: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"{name} must be a non-empty string.")
    return value.strip()


def _sha(name: str, value: str) -> str:
    value = _text(name, value).lower()
    if len(value) != 64 or any(ch not in "0123456789abcdef" for ch in value):
        raise ValidationError(
            f"{name} must be a 64-character hexadecimal digest."
        )
    return value


def _nonnegative(name: str, value: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValidationError(f"{name} must be a non-negative integer.")
    return value


@dataclass(frozen=True, slots=True)
class ScientificCampaignResult:
    campaign_id: str
    campaign_sha256: str
    graph_sha256: str
    state_sha256: str
    study_id: str
    study_sha256: str
    matrix_id: str
    matrix_sha256: str
    observation_batch_sha256: str
    analysis_pipeline_sha256: str
    statistics_report_sha256: str
    inference_report_sha256: str
    ranking_report_sha256: str
    discovery_report_sha256: str
    hypothesis_evidence_sha256: str | None
    node_count: int
    successful_node_count: int
    failed_node_count: int
    blocked_node_count: int
    skipped_node_count: int
    observation_count: int
    provenance_record_count: int

    def __post_init__(self) -> None:
        for name in (
            "campaign_id",
            "study_id",
            "matrix_id",
        ):
            object.__setattr__(
                self,
                name,
                _text(name, getattr(self, name)),
            )

        for name in (
            "campaign_sha256",
            "graph_sha256",
            "state_sha256",
            "study_sha256",
            "matrix_sha256",
            "observation_batch_sha256",
            "analysis_pipeline_sha256",
            "statistics_report_sha256",
            "inference_report_sha256",
            "ranking_report_sha256",
            "discovery_report_sha256",
        ):
            object.__setattr__(
                self,
                name,
                _sha(name, getattr(self, name)),
            )

        if self.hypothesis_evidence_sha256 is not None:
            object.__setattr__(
                self,
                "hypothesis_evidence_sha256",
                _sha(
                    "hypothesis_evidence_sha256",
                    self.hypothesis_evidence_sha256,
                ),
            )

        for name in (
            "node_count",
            "successful_node_count",
            "failed_node_count",
            "blocked_node_count",
            "skipped_node_count",
            "observation_count",
            "provenance_record_count",
        ):
            object.__setattr__(
                self,
                name,
                _nonnegative(name, getattr(self, name)),
            )

        terminal_total = (
            self.successful_node_count
            + self.failed_node_count
            + self.blocked_node_count
            + self.skipped_node_count
        )

        if terminal_total != self.node_count:
            raise ValidationError(
                "K7 node status counts must sum to node_count."
            )

        if self.observation_count != self.provenance_record_count:
            raise ValidationError(
                "K7 observation/provenance counts must match."
            )

    @property
    def complete(self) -> bool:
        return (
            self.node_count > 0
            and self.successful_node_count == self.node_count
            and self.failed_node_count == 0
            and self.blocked_node_count == 0
            and self.skipped_node_count == 0
        )

    def identity_payload(self) -> dict[str, Any]:
        return {
            "schema_version": "k7.0",
            "campaign_id": self.campaign_id,
            "campaign_sha256": self.campaign_sha256,
            "graph_sha256": self.graph_sha256,
            "state_sha256": self.state_sha256,
            "study_id": self.study_id,
            "study_sha256": self.study_sha256,
            "matrix_id": self.matrix_id,
            "matrix_sha256": self.matrix_sha256,
            "observation_batch_sha256": self.observation_batch_sha256,
            "analysis_pipeline_sha256": self.analysis_pipeline_sha256,
            "statistics_report_sha256": self.statistics_report_sha256,
            "inference_report_sha256": self.inference_report_sha256,
            "ranking_report_sha256": self.ranking_report_sha256,
            "discovery_report_sha256": self.discovery_report_sha256,
            "hypothesis_evidence_sha256": self.hypothesis_evidence_sha256,
            "node_count": self.node_count,
            "successful_node_count": self.successful_node_count,
            "failed_node_count": self.failed_node_count,
            "blocked_node_count": self.blocked_node_count,
            "skipped_node_count": self.skipped_node_count,
            "observation_count": self.observation_count,
            "provenance_record_count": self.provenance_record_count,
        }

    @property
    def result_sha256(self) -> str:
        return sha256_json(self.identity_payload())

    def to_dict(self) -> dict[str, Any]:
        payload = self.identity_payload()
        payload["complete"] = self.complete
        payload["result_sha256"] = self.result_sha256
        return payload
