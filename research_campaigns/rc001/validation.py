from __future__ import annotations

from collections.abc import Mapping, Sequence
import math
import re
from typing import Any

from .contracts import (
    BlindedCase,
    HiddenTargetRecord,
    SealedModelResponse,
    TargetReveal,
    stable_sha256,
)


FORBIDDEN_MODEL_VISIBLE_KEYS = {
    "target",
    "target_value",
    "target_gap",
    "next_gap",
    "expected_gap",
    "expected_value",
    "actual_gap",
    "actual_value",
    "ground_truth",
    "correct_answer",
    "answer_key",
    "gold_label",
    "label",
    "hidden_target",
    "reveal_nonce",
    "target_reveal",
    "y_true",
    "y_target",
}

_FORBIDDEN_NORMALIZED_KEYS = {
    re.sub(r"[^a-z0-9]+", "", key.lower())
    for key in FORBIDDEN_MODEL_VISIBLE_KEYS
}


def _normalize_key(key: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", key.strip().lower())


def _validate_hex_sha256(name: str, value: str) -> None:
    if not isinstance(value, str) or len(value) != 64:
        raise ValueError(f"{name} must contain 64 hexadecimal characters.")
    try:
        int(value, 16)
    except ValueError as exc:
        raise ValueError(f"{name} must be hexadecimal.") from exc


def _find_forbidden_key(value: Any, path: str = "$") -> str | None:
    if isinstance(value, Mapping):
        for key, child in value.items():
            if not isinstance(key, str):
                return f"{path}.<non-string-key>"
            normalized = _normalize_key(key)
            if normalized in _FORBIDDEN_NORMALIZED_KEYS:
                return f"{path}.{key}"
            found = _find_forbidden_key(child, f"{path}.{key}")
            if found:
                return found
    elif isinstance(value, Sequence) and not isinstance(
        value, (str, bytes, bytearray)
    ):
        for index, child in enumerate(value):
            found = _find_forbidden_key(child, f"{path}[{index}]")
            if found:
                return found
    return None


def _validate_json_safe(value: Any, path: str = "$") -> None:
    if value is None or isinstance(value, (str, bool, int)):
        return

    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError(f"non-finite float is not allowed at {path}.")
        return

    if isinstance(value, Mapping):
        for key, child in value.items():
            if not isinstance(key, str):
                raise TypeError(
                    f"model-visible mapping key must be str at {path}."
                )
            _validate_json_safe(child, f"{path}.{key}")
        return

    if isinstance(value, (list, tuple)):
        for index, child in enumerate(value):
            _validate_json_safe(child, f"{path}[{index}]")
        return

    raise TypeError(
        f"model-visible value at {path} is not JSON-safe: "
        f"{type(value).__name__}."
    )


def validate_no_secret_exposure(
    value: Any,
    *,
    secrets: Sequence[str],
    path: str = "$",
) -> None:
    active = tuple(secret for secret in secrets if secret)

    if isinstance(value, str):
        for secret in active:
            if secret in value:
                raise ValueError(
                    f"secret material is model-visible at {path}."
                )
        return

    if isinstance(value, Mapping):
        for key, child in value.items():
            validate_no_secret_exposure(
                child,
                secrets=active,
                path=f"{path}.{key}",
            )
        return

    if isinstance(value, Sequence) and not isinstance(
        value, (str, bytes, bytearray)
    ):
        for index, child in enumerate(value):
            validate_no_secret_exposure(
                child,
                secrets=active,
                path=f"{path}[{index}]",
            )


def validate_model_visible_payload(payload: Mapping[str, Any]) -> None:
    if not isinstance(payload, Mapping):
        raise TypeError("model-visible payload must be a mapping.")

    _validate_json_safe(payload)

    forbidden = _find_forbidden_key(payload)
    if forbidden:
        raise ValueError(
            f"plaintext target-bearing field is model-visible at {forbidden}."
        )


def validate_hidden_target_record(record: HiddenTargetRecord) -> None:
    if not isinstance(record, HiddenTargetRecord):
        raise TypeError("record must be HiddenTargetRecord.")

    if not isinstance(record.case_id, str) or not record.case_id.strip():
        raise ValueError("hidden target case_id must be non-empty.")

    if not isinstance(record.actual_value, int) or isinstance(
        record.actual_value, bool
    ):
        raise TypeError("hidden target actual_value must be an integer.")

    if not isinstance(record.reveal_nonce, str) or len(record.reveal_nonce) < 32:
        raise ValueError(
            "hidden target reveal_nonce must contain at least 32 characters."
        )

    _validate_hex_sha256(
        "target_commitment_sha256",
        record.target_commitment_sha256,
    )

    expected = stable_sha256(
        {
            "case_id": record.case_id,
            "actual_value": record.actual_value,
            "reveal_nonce": record.reveal_nonce,
        }
    )

    if expected != record.target_commitment_sha256:
        raise ValueError("hidden target commitment identity is invalid.")


def validate_blinded_case(case: BlindedCase) -> None:
    if not isinstance(case, BlindedCase):
        raise TypeError("case must be BlindedCase.")

    if not isinstance(case.case_id, str) or not case.case_id.strip():
        raise ValueError("case_id must be non-empty.")

    if not isinstance(case.sequence_index, int) or case.sequence_index < 0:
        raise ValueError("sequence_index must be a non-negative integer.")

    if not isinstance(case.window_size, int) or case.window_size <= 0:
        raise ValueError("window_size must be a positive integer.")

    if not isinstance(case.prompt_text, str) or not case.prompt_text.strip():
        raise ValueError("prompt_text must be non-empty.")

    _validate_hex_sha256("prompt_sha256", case.prompt_sha256)
    _validate_hex_sha256(
        "target_commitment_sha256",
        case.target_commitment_sha256,
    )

    expected_prompt_sha = stable_sha256(
        {
            "case_id": case.case_id,
            "prompt_text": case.prompt_text,
        }
    )

    if expected_prompt_sha != case.prompt_sha256:
        raise ValueError("prompt_sha256 does not match prompt identity.")

    validate_model_visible_payload(case.model_visible_payload())


def validate_sealed_response(response: SealedModelResponse) -> None:
    if not isinstance(response, SealedModelResponse):
        raise TypeError("response must be SealedModelResponse.")

    if not isinstance(response.case_id, str) or not response.case_id.strip():
        raise ValueError("sealed response case_id must be non-empty.")

    if not isinstance(response.response_text, str):
        raise TypeError("response_text must be a string.")

    if response.parsed_prediction is not None and (
        not isinstance(response.parsed_prediction, int)
        or isinstance(response.parsed_prediction, bool)
    ):
        raise TypeError("parsed_prediction must be an integer or None.")

    if response.confidence is not None and (
        not isinstance(response.confidence, int)
        or isinstance(response.confidence, bool)
        or not 0 <= response.confidence <= 100
    ):
        raise ValueError("confidence must be an integer from 0 to 100 or None.")

    if not isinstance(response.seal_sequence, int) or isinstance(
        response.seal_sequence, bool
    ) or response.seal_sequence < 1:
        raise ValueError("seal_sequence must be a positive integer.")

    _validate_hex_sha256("response_sha256", response.response_sha256)

    if not response.verify_identity():
        raise ValueError("sealed response identity is invalid.")


def validate_target_reveal(reveal: TargetReveal) -> None:
    if not isinstance(reveal, TargetReveal):
        raise TypeError("reveal must be TargetReveal.")

    if not isinstance(reveal.case_id, str) or not reveal.case_id.strip():
        raise ValueError("target reveal case_id must be non-empty.")

    if not isinstance(reveal.actual_value, int) or isinstance(
        reveal.actual_value, bool
    ):
        raise TypeError("target reveal actual_value must be an integer.")

    if not isinstance(reveal.reveal_nonce, str) or len(reveal.reveal_nonce) < 32:
        raise ValueError("target reveal nonce must contain at least 32 characters.")

    _validate_hex_sha256(
        "target_commitment_sha256",
        reveal.target_commitment_sha256,
    )
    _validate_hex_sha256("response_sha256", reveal.response_sha256)
    _validate_hex_sha256("reveal_sha256", reveal.reveal_sha256)

    if not isinstance(reveal.seal_sequence, int) or isinstance(
        reveal.seal_sequence, bool
    ) or reveal.seal_sequence < 1:
        raise ValueError("seal_sequence must be a positive integer.")

    if not isinstance(reveal.reveal_sequence, int) or isinstance(
        reveal.reveal_sequence, bool
    ) or reveal.reveal_sequence < 1:
        raise ValueError("reveal_sequence must be a positive integer.")

    if reveal.reveal_sequence <= reveal.seal_sequence:
        raise ValueError("reveal_sequence must be greater than seal_sequence.")

    if not reveal.verify_identity():
        raise ValueError("target reveal identity is invalid.")
