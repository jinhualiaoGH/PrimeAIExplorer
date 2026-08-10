from __future__ import annotations

from dataclasses import replace
import pytest

from research_campaigns.rc001 import (
    BlindedEvaluationProtocol,
    FORBIDDEN_MODEL_VISIBLE_KEYS,
    validate_model_visible_payload,
)

NONCE = "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"

def build_case():
    hidden = BlindedEvaluationProtocol.commit_target(
        case_id="CASE-1",
        actual_value=24,
        reveal_nonce=NONCE,
    )
    case = BlindedEvaluationProtocol.build_blinded_case(
        case_id="CASE-1",
        sequence_index=100,
        window_size=8,
        prompt_text="Observed gaps: 6 4 2 10 8 18 24 4. Predict the next gap.",
        hidden_target=hidden,
        payload={
            "observation_window": [6, 4, 2, 10, 8, 18, 24, 4],
            "response_contract": {
                "prediction": "integer",
                "confidence": "0-100",
            },
        },
    )
    return hidden, case

def seal(case, prediction=6, confidence=42, seal_sequence=10):
    return BlindedEvaluationProtocol.seal_response(
        case=case,
        response_text='{"prediction":6,"confidence":42,"explanation":"x"}',
        parsed_prediction=prediction,
        confidence=confidence,
        seal_sequence=seal_sequence,
    )

def test_01_commitment_is_salted_and_sealed():
    hidden, _ = build_case()
    unsalted = __import__(
        "research_campaigns.rc001.contracts",
        fromlist=["stable_sha256"],
    ).stable_sha256({"case_id": "CASE-1", "actual_value": 24})
    assert hidden.actual_value == 24
    assert len(hidden.target_commitment_sha256) == 64
    assert hidden.target_commitment_sha256 != unsalted

def test_02_blinded_case_has_no_plaintext_target_field():
    hidden, case = build_case()
    visible = case.model_visible_payload()
    assert "actual_value" not in visible
    assert "reveal_nonce" not in visible
    assert hidden.reveal_nonce not in repr(visible)

def test_03_model_visible_payload_rejects_actual_value():
    with pytest.raises(ValueError):
        validate_model_visible_payload({"actual_value": 24})

def test_04_model_visible_payload_rejects_nested_target():
    with pytest.raises(ValueError):
        validate_model_visible_payload({"safe": {"answer_key": 24}})

def test_05_model_visible_payload_accepts_observations():
    validate_model_visible_payload({"observation_window": [2, 4, 6, 8]})

def test_06_forbidden_keys_include_ground_truth():
    assert "ground_truth" in FORBIDDEN_MODEL_VISIBLE_KEYS

def test_07_case_commitment_matches_hidden_target():
    hidden, case = build_case()
    assert case.target_commitment_sha256 == hidden.target_commitment_sha256

def test_08_case_rejects_wrong_hidden_target_identity():
    hidden, _ = build_case()
    with pytest.raises(ValueError):
        BlindedEvaluationProtocol.build_blinded_case(
            case_id="OTHER",
            sequence_index=1,
            window_size=4,
            prompt_text="x",
            hidden_target=hidden,
        )

def test_09_response_seal_is_deterministic():
    _, case = build_case()
    assert seal(case).response_sha256 == seal(case).response_sha256

def test_10_response_seal_changes_with_response_text():
    _, case = build_case()
    a = seal(case)
    b = BlindedEvaluationProtocol.seal_response(
        case=case,
        response_text='{"prediction":8}',
        parsed_prediction=8,
        confidence=42,
        seal_sequence=10,
    )
    assert a.response_sha256 != b.response_sha256

def test_11_response_seal_changes_with_prediction():
    _, case = build_case()
    assert seal(case, prediction=6).response_sha256 != seal(case, prediction=8).response_sha256

def test_12_response_seal_changes_with_confidence():
    _, case = build_case()
    assert seal(case, confidence=42).response_sha256 != seal(case, confidence=43).response_sha256

def test_13_response_seal_changes_with_sequence():
    _, case = build_case()
    assert seal(case, seal_sequence=10).response_sha256 != seal(case, seal_sequence=11).response_sha256

def test_14_invalid_confidence_rejected():
    _, case = build_case()
    with pytest.raises(ValueError):
        seal(case, confidence=101)

def test_15_reveal_before_seal_sequence_rejected():
    hidden, case = build_case()
    sealed = seal(case, seal_sequence=10)
    with pytest.raises(ValueError):
        BlindedEvaluationProtocol.reveal_target(
            case=case,
            hidden_target=hidden,
            sealed_response=sealed,
            reveal_sequence=10,
        )

def test_16_reveal_after_seal_succeeds():
    hidden, case = build_case()
    sealed = seal(case, seal_sequence=10)
    reveal = BlindedEvaluationProtocol.reveal_target(
        case=case,
        hidden_target=hidden,
        sealed_response=sealed,
        reveal_sequence=11,
    )
    assert reveal.actual_value == 24
    assert reveal.response_sha256 == sealed.response_sha256

def test_17_tampered_hidden_target_rejected():
    hidden, case = build_case()
    sealed = seal(case)
    with pytest.raises(ValueError):
        BlindedEvaluationProtocol.reveal_target(
            case=case,
            hidden_target=replace(hidden, actual_value=26),
            sealed_response=sealed,
            reveal_sequence=11,
        )

def test_18_tampered_hidden_nonce_rejected():
    hidden, case = build_case()
    sealed = seal(case)
    with pytest.raises(ValueError):
        BlindedEvaluationProtocol.reveal_target(
            case=case,
            hidden_target=replace(hidden, reveal_nonce="f" * 64),
            sealed_response=sealed,
            reveal_sequence=11,
        )

def test_19_tampered_response_text_rejected():
    hidden, case = build_case()
    sealed = seal(case)
    with pytest.raises(ValueError):
        BlindedEvaluationProtocol.reveal_target(
            case=case,
            hidden_target=hidden,
            sealed_response=replace(sealed, response_text="tampered"),
            reveal_sequence=11,
        )

def test_20_tampered_response_prediction_rejected():
    hidden, case = build_case()
    sealed = seal(case)
    with pytest.raises(ValueError):
        BlindedEvaluationProtocol.reveal_target(
            case=case,
            hidden_target=hidden,
            sealed_response=replace(sealed, parsed_prediction=999),
            reveal_sequence=11,
        )

def test_21_wrong_case_response_rejected():
    hidden, case = build_case()
    sealed = seal(case)
    other_hidden = BlindedEvaluationProtocol.commit_target(
        case_id="CASE-2", actual_value=6, reveal_nonce="a" * 64
    )
    other_case = BlindedEvaluationProtocol.build_blinded_case(
        case_id="CASE-2",
        sequence_index=101,
        window_size=8,
        prompt_text="other",
        hidden_target=other_hidden,
    )
    with pytest.raises(ValueError):
        BlindedEvaluationProtocol.reveal_target(
            case=other_case,
            hidden_target=other_hidden,
            sealed_response=sealed,
            reveal_sequence=11,
        )

def test_22_reveal_identity_is_deterministic():
    hidden, case = build_case()
    sealed = seal(case)
    a = BlindedEvaluationProtocol.reveal_target(
        case=case, hidden_target=hidden, sealed_response=sealed, reveal_sequence=11
    )
    b = BlindedEvaluationProtocol.reveal_target(
        case=case, hidden_target=hidden, sealed_response=sealed, reveal_sequence=11
    )
    assert a.reveal_sha256 == b.reveal_sha256

def test_23_score_requires_reveal():
    _, case = build_case()
    sealed = seal(case)
    with pytest.raises(TypeError):
        BlindedEvaluationProtocol.score(
            sealed_response=sealed,
            reveal=None,  # type: ignore[arg-type]
        )

def test_24_score_after_reveal():
    hidden, case = build_case()
    sealed = seal(case, prediction=24, confidence=80)
    reveal = BlindedEvaluationProtocol.reveal_target(
        case=case, hidden_target=hidden, sealed_response=sealed, reveal_sequence=11
    )
    score = BlindedEvaluationProtocol.score(sealed_response=sealed, reveal=reveal)
    assert score.exact_match is True
    assert score.absolute_error == 0
    assert score.squared_error == 0
    assert score.confidence_error == pytest.approx(0.2)

def test_25_wrong_prediction_score():
    hidden, case = build_case()
    sealed = seal(case, prediction=6, confidence=42)
    reveal = BlindedEvaluationProtocol.reveal_target(
        case=case, hidden_target=hidden, sealed_response=sealed, reveal_sequence=11
    )
    score = BlindedEvaluationProtocol.score(sealed_response=sealed, reveal=reveal)
    assert score.exact_match is False
    assert score.absolute_error == 18
    assert score.squared_error == 324
    assert score.confidence_error == pytest.approx(0.42)

def test_26_score_identity_verifies():
    hidden, case = build_case()
    sealed = seal(case)
    reveal = BlindedEvaluationProtocol.reveal_target(
        case=case, hidden_target=hidden, sealed_response=sealed, reveal_sequence=11
    )
    assert BlindedEvaluationProtocol.score(
        sealed_response=sealed, reveal=reveal
    ).verify_identity()

def test_27_tampered_reveal_response_reference_rejected():
    hidden, case = build_case()
    sealed = seal(case)
    reveal = BlindedEvaluationProtocol.reveal_target(
        case=case, hidden_target=hidden, sealed_response=sealed, reveal_sequence=11
    )
    with pytest.raises(ValueError):
        BlindedEvaluationProtocol.score(
            sealed_response=sealed,
            reveal=replace(reveal, response_sha256="0" * 64),
        )

def test_28_commitment_changes_with_nonce():
    a = BlindedEvaluationProtocol.commit_target(
        case_id="C", actual_value=24, reveal_nonce="a" * 64
    )
    b = BlindedEvaluationProtocol.commit_target(
        case_id="C", actual_value=24, reveal_nonce="b" * 64
    )
    assert a.target_commitment_sha256 != b.target_commitment_sha256

def test_29_commitment_changes_with_target():
    a = BlindedEvaluationProtocol.commit_target(
        case_id="C", actual_value=24, reveal_nonce="a" * 64
    )
    b = BlindedEvaluationProtocol.commit_target(
        case_id="C", actual_value=26, reveal_nonce="a" * 64
    )
    assert a.target_commitment_sha256 != b.target_commitment_sha256

def test_30_rc001_blinded_protocol_smoke():
    hidden, case = build_case()
    visible = case.model_visible_payload()
    assert "actual_value" not in repr(visible)
    assert hidden.reveal_nonce not in repr(visible)

    sealed = BlindedEvaluationProtocol.seal_response(
        case=case,
        response_text='{"prediction":6,"confidence":42}',
        parsed_prediction=6,
        confidence=42,
        seal_sequence=100,
    )
    reveal = BlindedEvaluationProtocol.reveal_target(
        case=case,
        hidden_target=hidden,
        sealed_response=sealed,
        reveal_sequence=101,
    )
    score = BlindedEvaluationProtocol.score(
        sealed_response=sealed,
        reveal=reveal,
    )
    assert sealed.verify_identity()
    assert reveal.verify_identity()
    assert score.verify_identity()
    assert reveal.seal_sequence < reveal.reveal_sequence
