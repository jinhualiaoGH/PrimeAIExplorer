from __future__ import annotations

from dataclasses import dataclass
import json
from typing import Any

from kernel.exceptions import ValidationError

from .identity import sha256_json
from .result_contracts import ScientificCampaignResult


@dataclass(frozen=True, slots=True)
class PublicationArtifact:
    name: str
    media_type: str
    content: bytes

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValidationError(
                "publication artifact name must be non-empty."
            )
        if not isinstance(self.media_type, str) or not self.media_type.strip():
            raise ValidationError(
                "publication artifact media_type must be non-empty."
            )
        if not isinstance(self.content, bytes):
            raise ValidationError(
                "publication artifact content must be bytes."
            )

    @property
    def size_bytes(self) -> int:
        return len(self.content)

    @property
    def sha256(self) -> str:
        import hashlib
        return hashlib.sha256(self.content).hexdigest()

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "media_type": self.media_type,
            "size_bytes": self.size_bytes,
            "sha256": self.sha256,
        }


@dataclass(frozen=True, slots=True)
class ScientificPublicationBundle:
    result_sha256: str
    artifacts: tuple[PublicationArtifact, ...]

    def __post_init__(self) -> None:
        artifacts = tuple(
            sorted(
                self.artifacts,
                key=lambda item: item.name,
            )
        )

        names = [
            item.name
            for item in artifacts
        ]

        if len(names) != len(set(names)):
            raise ValidationError(
                "publication artifact names must be unique."
            )

        object.__setattr__(
            self,
            "artifacts",
            artifacts,
        )

    @property
    def bundle_sha256(self) -> str:
        return sha256_json(
            {
                "schema_version": "k7.0",
                "result_sha256": self.result_sha256,
                "artifacts": [
                    item.to_dict()
                    for item in self.artifacts
                ],
            }
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": "k7.0",
            "result_sha256": self.result_sha256,
            "artifacts": [
                item.to_dict()
                for item in self.artifacts
            ],
            "bundle_sha256": self.bundle_sha256,
        }


def result_json_bytes(
    result: ScientificCampaignResult,
) -> bytes:
    if not isinstance(result, ScientificCampaignResult):
        raise ValidationError(
            "result must be ScientificCampaignResult."
        )

    return (
        json.dumps(
            result.to_dict(),
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
        )
        + "\n"
    ).encode("utf-8")


def result_markdown_text(
    result: ScientificCampaignResult,
) -> str:
    if not isinstance(result, ScientificCampaignResult):
        raise ValidationError(
            "result must be ScientificCampaignResult."
        )

    hypothesis = (
        result.hypothesis_evidence_sha256
        if result.hypothesis_evidence_sha256 is not None
        else "not available"
    )

    lines = [
        "# PrimeAIExplorer Scientific Campaign Result",
        "",
        "## Campaign",
        "",
        f"- Campaign ID: `{result.campaign_id}`",
        f"- Campaign SHA-256: `{result.campaign_sha256}`",
        f"- Graph SHA-256: `{result.graph_sha256}`",
        f"- State SHA-256: `{result.state_sha256}`",
        f"- Result SHA-256: `{result.result_sha256}`",
        "",
        "## Scientific Study",
        "",
        f"- Study ID: `{result.study_id}`",
        f"- Study SHA-256: `{result.study_sha256}`",
        f"- Matrix ID: `{result.matrix_id}`",
        f"- Matrix SHA-256: `{result.matrix_sha256}`",
        "",
        "## Execution Summary",
        "",
        f"- Nodes: {result.node_count}",
        f"- Succeeded: {result.successful_node_count}",
        f"- Failed: {result.failed_node_count}",
        f"- Blocked: {result.blocked_node_count}",
        f"- Skipped: {result.skipped_node_count}",
        f"- Complete: {'yes' if result.complete else 'no'}",
        "",
        "## Observation Summary",
        "",
        f"- Observations: {result.observation_count}",
        f"- Provenance records: {result.provenance_record_count}",
        f"- Observation batch SHA-256: `{result.observation_batch_sha256}`",
        "",
        "## Comparative Analysis",
        "",
        f"- K6 pipeline SHA-256: `{result.analysis_pipeline_sha256}`",
        f"- J3 statistics report SHA-256: `{result.statistics_report_sha256}`",
        f"- J4 inference report SHA-256: `{result.inference_report_sha256}`",
        f"- J5 ranking report SHA-256: `{result.ranking_report_sha256}`",
        f"- J6 discovery report SHA-256: `{result.discovery_report_sha256}`",
        f"- J7 hypothesis/evidence SHA-256: `{hypothesis}`",
        "",
        "## Reproducibility",
        "",
        "This artifact is a deterministic K7 synthesis of the frozen K1-K6",
        "scientific campaign identity and analysis chain. It packages the",
        "scientific result without altering the upstream analysis.",
        "",
    ]

    return "\n".join(lines)


def build_publication_bundle(
    result: ScientificCampaignResult,
) -> ScientificPublicationBundle:
    json_artifact = PublicationArtifact(
        name="scientific_campaign_result.json",
        media_type="application/json",
        content=result_json_bytes(result),
    )

    markdown_artifact = PublicationArtifact(
        name="scientific_campaign_result.md",
        media_type="text/markdown",
        content=result_markdown_text(result).encode("utf-8"),
    )

    return ScientificPublicationBundle(
        result_sha256=result.result_sha256,
        artifacts=(
            json_artifact,
            markdown_artifact,
        ),
    )
