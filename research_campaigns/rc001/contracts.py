from __future__ import annotations

from dataclasses import dataclass, field
from hashlib import sha256
import json
from typing import Any, Mapping


def canonical_json(value: Any) -> str:
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )


def stable_sha256(value: Any) -> str:
    return sha256(canonical_json(value).encode("utf-8")).hexdigest()


@dataclass(frozen=True, slots=True)
class BlindedCase:
    case_id: str
    sequence_index: int
    window_size: int
    prompt_text: str
    prompt_sha256: str
    target_commitment_sha256: str
    payload: Mapping[str, Any] = field(default_factory=dict)

    def model_visible_payload(self) -> dict[str, Any]:
        return {
            "case_id": self.case_id,
            "sequence_index": self.sequence_index,
            "window_size": self.window_size,
            "prompt_text": self.prompt_text,
            "prompt_sha256": self.prompt_sha256,
            "target_commitment_sha256": self.target_commitment_sha256,
            "payload": dict(self.payload),
        }


@dataclass(frozen=True, slots=True)
class HiddenTargetRecord:
    case_id: str
    actual_value: int
    reveal_nonce: str
    target_commitment_sha256: str


@dataclass(frozen=True, slots=True)
class SealedModelResponse:
    case_id: str
    response_text: str
    parsed_prediction: int | None
    confidence: int | None
    seal_sequence: int
    response_sha256: str

    def identity_payload(self) -> dict[str, Any]:
        return {
            "case_id": self.case_id,
            "response_text": self.response_text,
            "parsed_prediction": self.parsed_prediction,
            "confidence": self.confidence,
            "seal_sequence": self.seal_sequence,
        }

    def verify_identity(self) -> bool:
        return stable_sha256(self.identity_payload()) == self.response_sha256


@dataclass(frozen=True, slots=True)
class TargetReveal:
    case_id: str
    actual_value: int
    reveal_nonce: str
    target_commitment_sha256: str
    response_sha256: str
    seal_sequence: int
    reveal_sequence: int
    reveal_sha256: str

    def identity_payload(self) -> dict[str, Any]:
        return {
            "case_id": self.case_id,
            "actual_value": self.actual_value,
            "reveal_nonce": self.reveal_nonce,
            "target_commitment_sha256": self.target_commitment_sha256,
            "response_sha256": self.response_sha256,
            "seal_sequence": self.seal_sequence,
            "reveal_sequence": self.reveal_sequence,
        }

    def verify_identity(self) -> bool:
        return stable_sha256(self.identity_payload()) == self.reveal_sha256


@dataclass(frozen=True, slots=True)
class BlindedEvaluationScore:
    case_id: str
    prediction: int
    actual_value: int
    exact_match: bool
    absolute_error: int
    squared_error: int
    confidence: int | None
    confidence_error: float | None
    response_sha256: str
    reveal_sha256: str
    score_sha256: str

    def identity_payload(self) -> dict[str, Any]:
        return {
            "case_id": self.case_id,
            "prediction": self.prediction,
            "actual_value": self.actual_value,
            "exact_match": self.exact_match,
            "absolute_error": self.absolute_error,
            "squared_error": self.squared_error,
            "confidence": self.confidence,
            "confidence_error": self.confidence_error,
            "response_sha256": self.response_sha256,
            "reveal_sha256": self.reveal_sha256,
        }

    def verify_identity(self) -> bool:
        return stable_sha256(self.identity_payload()) == self.score_sha256
