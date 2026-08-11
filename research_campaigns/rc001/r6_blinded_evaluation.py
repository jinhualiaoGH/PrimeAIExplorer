from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from typing import Any
import json


@dataclass(frozen=True)
class BlindedResponse:
    blind_id: str
    case_id: str
    response: Any
    source_path: str
    source_sha256: str


@dataclass(frozen=True)
class EvaluationRecord:
    blind_id: str
    case_id: str
    passed: bool
    score: float
    evaluator: str
    evidence_sha256: str


PROHIBITED_IDENTITY_KEYS = {
    "provider",
    "provider_id",
    "provider_name",
    "model",
    "model_id",
    "model_name",
}


def _sha256_file(path: Path) -> str:
    h = sha256()

    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)

    return h.hexdigest()


def _assert_identity_blinded(payload: Any) -> None:
    if isinstance(payload, dict):

        lowered = {
            str(key).strip().lower()
            for key in payload
        }

        leaked = sorted(
            lowered & PROHIBITED_IDENTITY_KEYS
        )

        if leaked:
            raise ValueError(
                "Provider/model identity leaked into blinded payload: "
                + ", ".join(leaked)
            )

        for value in payload.values():
            _assert_identity_blinded(value)

    elif isinstance(payload, list):
        for value in payload:
            _assert_identity_blinded(value)


def load_blinded_response(path: str | Path) -> BlindedResponse:
    source = Path(path)

    payload = json.loads(
        source.read_text(encoding="utf-8")
    )

    _assert_identity_blinded(payload)

    blind_id = str(payload["blind_id"])
    case_id = str(payload["case_id"])

    if "response" not in payload:
        raise ValueError(
            f"Missing response field: {source}"
        )

    return BlindedResponse(
        blind_id=blind_id,
        case_id=case_id,
        response=payload["response"],
        source_path=str(source),
        source_sha256=_sha256_file(source),
    )


def evaluate_response(
    response: BlindedResponse,
    *,
    expected_answer: Any,
    evaluator: str = "exact",
) -> EvaluationRecord:

    if evaluator != "exact":
        raise ValueError(
            f"Unsupported evaluator: {evaluator}"
        )

    passed = response.response == expected_answer
    score = 1.0 if passed else 0.0

    evidence = {
        "blind_id": response.blind_id,
        "case_id": response.case_id,
        "passed": passed,
        "score": score,
        "evaluator": evaluator,
        "source_sha256": response.source_sha256,
    }

    evidence_sha256 = sha256(
        json.dumps(
            evidence,
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
    ).hexdigest()

    return EvaluationRecord(
        blind_id=response.blind_id,
        case_id=response.case_id,
        passed=passed,
        score=score,
        evaluator=evaluator,
        evidence_sha256=evidence_sha256,
    )
