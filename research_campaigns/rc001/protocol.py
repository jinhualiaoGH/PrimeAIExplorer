from __future__ import annotations

from dataclasses import replace
import secrets
from typing import Any, Mapping

from .contracts import (
    BlindedCase,
    BlindedEvaluationScore,
    HiddenTargetRecord,
    SealedModelResponse,
    TargetReveal,
    stable_sha256,
)
from .validation import (
    validate_blinded_case,
    validate_hidden_target_record,
    validate_model_visible_payload,
    validate_no_secret_exposure,
    validate_sealed_response,
    validate_target_reveal,
)


class BlindedEvaluationProtocol:
    """RC001 response-seal-before-target-reveal research control."""

    @staticmethod
    def commit_target(
        *,
        case_id: str,
        actual_value: int,
        reveal_nonce: str | None = None,
    ) -> HiddenTargetRecord:
        nonce = reveal_nonce or secrets.token_hex(32)

        if not isinstance(case_id, str) or not case_id.strip():
            raise ValueError("case_id must be non-empty.")

        if not isinstance(actual_value, int) or isinstance(actual_value, bool):
            raise TypeError("actual_value must be an integer.")

        if not isinstance(nonce, str) or len(nonce) < 32:
            raise ValueError("reveal_nonce must contain at least 32 characters.")

        commitment = stable_sha256(
            {
                "case_id": case_id,
                "actual_value": actual_value,
                "reveal_nonce": nonce,
            }
        )

        record = HiddenTargetRecord(
            case_id=case_id,
            actual_value=actual_value,
            reveal_nonce=nonce,
            target_commitment_sha256=commitment,
        )

        validate_hidden_target_record(record)
        return record

    @staticmethod
    def build_blinded_case(
        *,
        case_id: str,
        sequence_index: int,
        window_size: int,
        prompt_text: str,
        hidden_target: HiddenTargetRecord,
        payload: Mapping[str, Any] | None = None,
    ) -> BlindedCase:
        validate_hidden_target_record(hidden_target)

        if hidden_target.case_id != case_id:
            raise ValueError("hidden target case_id does not match blinded case.")

        candidate_payload = dict(payload or {})

        # The target value can legitimately occur in an observation window.
        # The secret reveal nonce cannot legitimately be model-visible.
        validate_no_secret_exposure(
            prompt_text,
            secrets=(hidden_target.reveal_nonce,),
            path="$.prompt_text",
        )
        validate_no_secret_exposure(
            candidate_payload,
            secrets=(hidden_target.reveal_nonce,),
            path="$.payload",
        )

        validate_model_visible_payload(candidate_payload)

        prompt_sha256 = stable_sha256(
            {
                "case_id": case_id,
                "prompt_text": prompt_text,
            }
        )

        case = BlindedCase(
            case_id=case_id,
            sequence_index=sequence_index,
            window_size=window_size,
            prompt_text=prompt_text,
            prompt_sha256=prompt_sha256,
            target_commitment_sha256=hidden_target.target_commitment_sha256,
            payload=candidate_payload,
        )

        validate_blinded_case(case)
        validate_model_visible_payload(case.model_visible_payload())
        return case

    @staticmethod
    def seal_response(
        *,
        case: BlindedCase,
        response_text: str,
        parsed_prediction: int | None,
        confidence: int | None,
        seal_sequence: int,
    ) -> SealedModelResponse:
        validate_blinded_case(case)

        candidate = SealedModelResponse(
            case_id=case.case_id,
            response_text=response_text,
            parsed_prediction=parsed_prediction,
            confidence=confidence,
            seal_sequence=seal_sequence,
            response_sha256="",
        )

        sealed = replace(
            candidate,
            response_sha256=stable_sha256(candidate.identity_payload()),
        )

        validate_sealed_response(sealed)
        return sealed

    @staticmethod
    def reveal_target(
        *,
        case: BlindedCase,
        hidden_target: HiddenTargetRecord,
        sealed_response: SealedModelResponse,
        reveal_sequence: int,
    ) -> TargetReveal:
        validate_blinded_case(case)
        validate_hidden_target_record(hidden_target)
        validate_sealed_response(sealed_response)

        if case.case_id != hidden_target.case_id:
            raise ValueError("case and hidden target case_id differ.")

        if case.case_id != sealed_response.case_id:
            raise ValueError("case and sealed response case_id differ.")

        expected_commitment = stable_sha256(
            {
                "case_id": hidden_target.case_id,
                "actual_value": hidden_target.actual_value,
                "reveal_nonce": hidden_target.reveal_nonce,
            }
        )

        if expected_commitment != hidden_target.target_commitment_sha256:
            raise ValueError("hidden target commitment verification failed.")

        if expected_commitment != case.target_commitment_sha256:
            raise ValueError("blinded case target commitment does not match reveal.")

        if not isinstance(reveal_sequence, int) or isinstance(
            reveal_sequence, bool
        ):
            raise TypeError("reveal_sequence must be an integer.")

        if reveal_sequence <= sealed_response.seal_sequence:
            raise ValueError("target reveal must occur after response sealing.")

        candidate = TargetReveal(
            case_id=case.case_id,
            actual_value=hidden_target.actual_value,
            reveal_nonce=hidden_target.reveal_nonce,
            target_commitment_sha256=expected_commitment,
            response_sha256=sealed_response.response_sha256,
            seal_sequence=sealed_response.seal_sequence,
            reveal_sequence=reveal_sequence,
            reveal_sha256="",
        )

        reveal = replace(
            candidate,
            reveal_sha256=stable_sha256(candidate.identity_payload()),
        )

        validate_target_reveal(reveal)
        return reveal

    @staticmethod
    def score(
        *,
        sealed_response: SealedModelResponse,
        reveal: TargetReveal,
    ) -> BlindedEvaluationScore:
        validate_sealed_response(sealed_response)
        validate_target_reveal(reveal)

        if sealed_response.case_id != reveal.case_id:
            raise ValueError("sealed response and reveal case_id differ.")

        if sealed_response.response_sha256 != reveal.response_sha256:
            raise ValueError("target reveal references a different response.")

        if reveal.reveal_sequence <= sealed_response.seal_sequence:
            raise ValueError("target was not revealed after response sealing.")

        prediction = sealed_response.parsed_prediction
        if prediction is None:
            raise ValueError("cannot score a response without a parsed prediction.")

        actual = reveal.actual_value
        absolute_error = abs(prediction - actual)
        squared_error = absolute_error * absolute_error
        exact_match = prediction == actual

        confidence_error = None
        if sealed_response.confidence is not None:
            expected = 1.0 if exact_match else 0.0
            confidence_error = abs(
                sealed_response.confidence / 100.0 - expected
            )

        candidate = BlindedEvaluationScore(
            case_id=reveal.case_id,
            prediction=prediction,
            actual_value=actual,
            exact_match=exact_match,
            absolute_error=absolute_error,
            squared_error=squared_error,
            confidence=sealed_response.confidence,
            confidence_error=confidence_error,
            response_sha256=sealed_response.response_sha256,
            reveal_sha256=reveal.reveal_sha256,
            score_sha256="",
        )

        return replace(
            candidate,
            score_sha256=stable_sha256(candidate.identity_payload()),
        )
