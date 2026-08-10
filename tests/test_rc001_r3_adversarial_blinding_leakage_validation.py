from __future__ import annotations

from dataclasses import replace
import math

import pytest

from research_campaigns.rc001 import (
    BlindedEvaluationProtocol,
    validate_model_visible_payload,
)


NONCE_A = "a" * 64
NONCE_B = "b" * 64


def make(case_id="CASE-A", target=24, nonce=NONCE_A):
    hidden = BlindedEvaluationProtocol.commit_target(
        case_id=case_id,
        actual_value=target,
        reveal_nonce=nonce,
    )
    case = BlindedEvaluationProtocol.build_blinded_case(
        case_id=case_id,
        sequence_index=100,
        window_size=8,
        prompt_text="Observed gaps: 6 4 2 10 8 18 24 4. Predict next gap.",
        hidden_target=hidden,
        payload={"observation_window": [6, 4, 2, 10, 8, 18, 24, 4]},
    )
    sealed = BlindedEvaluationProtocol.seal_response(
        case=case,
        response_text='{"prediction":6,"confidence":42}',
        parsed_prediction=6,
        confidence=42,
        seal_sequence=100,
    )
    return hidden, case, sealed


@pytest.mark.parametrize(
    "key",
    [
        "actual_value",
        "Actual_Value",
        "ACTUAL-VALUE",
        "actual value",
        "actualValue",
        "target_gap",
        "Target-Gap",
        "target gap",
        "targetGap",
        "ground_truth",
        "Ground-Truth",
        "ground truth",
        "groundTruth",
        "answer_key",
        "answer-key",
        "answer key",
        "answerKey",
        "correct_answer",
        "correct-answer",
        "correct answer",
        "correctAnswer",
    ],
)
def test_01_alias_target_keys_are_rejected(key):
    with pytest.raises(ValueError):
        validate_model_visible_payload({key: 24})


def test_02_deeply_nested_alias_is_rejected():
    with pytest.raises(ValueError):
        validate_model_visible_payload(
            {"a": [{"b": {"Actual-Value": 24}}]}
        )


def test_03_non_string_key_is_rejected():
    with pytest.raises(TypeError):
        validate_model_visible_payload({1: "x"})


@pytest.mark.parametrize(
    "value",
    [
        {"x": {1, 2, 3}},
        {"x": b"secret"},
        {"x": object()},
    ],
)
def test_04_non_json_safe_objects_are_rejected(value):
    with pytest.raises(TypeError):
        validate_model_visible_payload(value)


@pytest.mark.parametrize("value", [math.nan, math.inf, -math.inf])
def test_05_non_finite_numbers_are_rejected(value):
    with pytest.raises(ValueError):
        validate_model_visible_payload({"x": value})


def test_06_nonce_in_prompt_is_rejected():
    hidden = BlindedEvaluationProtocol.commit_target(
        case_id="C",
        actual_value=24,
        reveal_nonce=NONCE_A,
    )
    with pytest.raises(ValueError):
        BlindedEvaluationProtocol.build_blinded_case(
            case_id="C",
            sequence_index=1,
            window_size=4,
            prompt_text=f"nonce={NONCE_A}",
            hidden_target=hidden,
        )


def test_07_nonce_in_nested_payload_is_rejected():
    hidden = BlindedEvaluationProtocol.commit_target(
        case_id="C",
        actual_value=24,
        reveal_nonce=NONCE_A,
    )
    with pytest.raises(ValueError):
        BlindedEvaluationProtocol.build_blinded_case(
            case_id="C",
            sequence_index=1,
            window_size=4,
            prompt_text="safe",
            hidden_target=hidden,
            payload={"x": [{"y": NONCE_A}]},
        )


def test_08_numeric_target_may_appear_as_observation():
    hidden = BlindedEvaluationProtocol.commit_target(
        case_id="C",
        actual_value=24,
        reveal_nonce=NONCE_A,
    )
    case = BlindedEvaluationProtocol.build_blinded_case(
        case_id="C",
        sequence_index=1,
        window_size=4,
        prompt_text="Observed: 24 4 6 8",
        hidden_target=hidden,
        payload={"observation_window": [24, 4, 6, 8]},
    )
    assert 24 in case.payload["observation_window"]


def test_09_commitment_substitution_cross_case_is_rejected():
    hidden_a, case_a, sealed_a = make("A", 24, NONCE_A)
    hidden_b, _, _ = make("B", 6, NONCE_B)
    with pytest.raises(ValueError):
        BlindedEvaluationProtocol.reveal_target(
            case=case_a,
            hidden_target=hidden_b,
            sealed_response=sealed_a,
            reveal_sequence=101,
        )


def test_10_commitment_substitution_same_case_is_rejected():
    hidden_a, case_a, sealed_a = make("A", 24, NONCE_A)
    hidden_alt = BlindedEvaluationProtocol.commit_target(
        case_id="A",
        actual_value=26,
        reveal_nonce=NONCE_B,
    )
    with pytest.raises(ValueError):
        BlindedEvaluationProtocol.reveal_target(
            case=case_a,
            hidden_target=hidden_alt,
            sealed_response=sealed_a,
            reveal_sequence=101,
        )


def test_11_cross_case_response_swap_is_rejected():
    hidden_a, case_a, _ = make("A", 24, NONCE_A)
    _, _, sealed_b = make("B", 6, NONCE_B)
    with pytest.raises(ValueError):
        BlindedEvaluationProtocol.reveal_target(
            case=case_a,
            hidden_target=hidden_a,
            sealed_response=sealed_b,
            reveal_sequence=101,
        )


def test_12_cross_case_reveal_swap_is_rejected():
    hidden_a, case_a, sealed_a = make("A", 24, NONCE_A)
    hidden_b, case_b, sealed_b = make("B", 6, NONCE_B)
    reveal_b = BlindedEvaluationProtocol.reveal_target(
        case=case_b,
        hidden_target=hidden_b,
        sealed_response=sealed_b,
        reveal_sequence=101,
    )
    with pytest.raises(ValueError):
        BlindedEvaluationProtocol.score(
            sealed_response=sealed_a,
            reveal=reveal_b,
        )


def test_13_cross_response_reveal_swap_same_case_is_rejected():
    hidden, case, sealed_1 = make("A", 24, NONCE_A)
    sealed_2 = BlindedEvaluationProtocol.seal_response(
        case=case,
        response_text='{"prediction":8,"confidence":50}',
        parsed_prediction=8,
        confidence=50,
        seal_sequence=101,
    )
    reveal_1 = BlindedEvaluationProtocol.reveal_target(
        case=case,
        hidden_target=hidden,
        sealed_response=sealed_1,
        reveal_sequence=102,
    )
    with pytest.raises(ValueError):
        BlindedEvaluationProtocol.score(
            sealed_response=sealed_2,
            reveal=reveal_1,
        )


def test_14_early_reveal_zero_is_rejected():
    hidden, case, sealed = make()
    with pytest.raises((TypeError, ValueError)):
        BlindedEvaluationProtocol.reveal_target(
            case=case,
            hidden_target=hidden,
            sealed_response=sealed,
            reveal_sequence=0,
        )


def test_15_early_reveal_negative_is_rejected():
    hidden, case, sealed = make()
    with pytest.raises((TypeError, ValueError)):
        BlindedEvaluationProtocol.reveal_target(
            case=case,
            hidden_target=hidden,
            sealed_response=sealed,
            reveal_sequence=-1,
        )


def test_16_boolean_reveal_sequence_is_rejected():
    hidden, case, sealed = make()
    with pytest.raises(TypeError):
        BlindedEvaluationProtocol.reveal_target(
            case=case,
            hidden_target=hidden,
            sealed_response=sealed,
            reveal_sequence=True,
        )


def test_17_boolean_seal_sequence_is_rejected():
    hidden = BlindedEvaluationProtocol.commit_target(
        case_id="C",
        actual_value=24,
        reveal_nonce=NONCE_A,
    )
    case = BlindedEvaluationProtocol.build_blinded_case(
        case_id="C",
        sequence_index=1,
        window_size=4,
        prompt_text="safe",
        hidden_target=hidden,
    )
    with pytest.raises(ValueError):
        BlindedEvaluationProtocol.seal_response(
            case=case,
            response_text="{}",
            parsed_prediction=6,
            confidence=50,
            seal_sequence=True,
        )


def test_18_response_hash_substitution_is_rejected():
    hidden, case, sealed = make()
    fake = replace(sealed, response_sha256="0" * 64)
    with pytest.raises(ValueError):
        BlindedEvaluationProtocol.reveal_target(
            case=case,
            hidden_target=hidden,
            sealed_response=fake,
            reveal_sequence=101,
        )


def test_19_prompt_hash_substitution_is_rejected():
    hidden, case, sealed = make()
    fake_case = replace(case, prompt_sha256="0" * 64)
    with pytest.raises(ValueError):
        BlindedEvaluationProtocol.reveal_target(
            case=fake_case,
            hidden_target=hidden,
            sealed_response=sealed,
            reveal_sequence=101,
        )


def test_20_target_commitment_substitution_in_case_is_rejected():
    hidden, case, sealed = make()
    fake_case = replace(case, target_commitment_sha256="0" * 64)
    with pytest.raises(ValueError):
        BlindedEvaluationProtocol.reveal_target(
            case=fake_case,
            hidden_target=hidden,
            sealed_response=sealed,
            reveal_sequence=101,
        )


def test_21_reveal_sequence_tampering_breaks_identity():
    hidden, case, sealed = make()
    reveal = BlindedEvaluationProtocol.reveal_target(
        case=case,
        hidden_target=hidden,
        sealed_response=sealed,
        reveal_sequence=101,
    )
    with pytest.raises(ValueError):
        BlindedEvaluationProtocol.score(
            sealed_response=sealed,
            reveal=replace(reveal, reveal_sequence=102),
        )


def test_22_reveal_target_tampering_breaks_identity():
    hidden, case, sealed = make()
    reveal = BlindedEvaluationProtocol.reveal_target(
        case=case,
        hidden_target=hidden,
        sealed_response=sealed,
        reveal_sequence=101,
    )
    with pytest.raises(ValueError):
        BlindedEvaluationProtocol.score(
            sealed_response=sealed,
            reveal=replace(reveal, actual_value=26),
        )


def test_23_reveal_nonce_tampering_breaks_identity():
    hidden, case, sealed = make()
    reveal = BlindedEvaluationProtocol.reveal_target(
        case=case,
        hidden_target=hidden,
        sealed_response=sealed,
        reveal_sequence=101,
    )
    with pytest.raises(ValueError):
        BlindedEvaluationProtocol.score(
            sealed_response=sealed,
            reveal=replace(reveal, reveal_nonce=NONCE_B),
        )


def test_24_response_text_tampering_breaks_identity():
    hidden, case, sealed = make()
    reveal = BlindedEvaluationProtocol.reveal_target(
        case=case,
        hidden_target=hidden,
        sealed_response=sealed,
        reveal_sequence=101,
    )
    with pytest.raises(ValueError):
        BlindedEvaluationProtocol.score(
            sealed_response=replace(sealed, response_text="tampered"),
            reveal=reveal,
        )


def test_25_prediction_tampering_breaks_identity():
    hidden, case, sealed = make()
    reveal = BlindedEvaluationProtocol.reveal_target(
        case=case,
        hidden_target=hidden,
        sealed_response=sealed,
        reveal_sequence=101,
    )
    with pytest.raises(ValueError):
        BlindedEvaluationProtocol.score(
            sealed_response=replace(sealed, parsed_prediction=999),
            reveal=reveal,
        )


def test_26_confidence_tampering_breaks_identity():
    hidden, case, sealed = make()
    reveal = BlindedEvaluationProtocol.reveal_target(
        case=case,
        hidden_target=hidden,
        sealed_response=sealed,
        reveal_sequence=101,
    )
    with pytest.raises(ValueError):
        BlindedEvaluationProtocol.score(
            sealed_response=replace(sealed, confidence=99),
            reveal=reveal,
        )


def test_27_seal_sequence_tampering_breaks_identity():
    hidden, case, sealed = make()
    reveal = BlindedEvaluationProtocol.reveal_target(
        case=case,
        hidden_target=hidden,
        sealed_response=sealed,
        reveal_sequence=101,
    )
    with pytest.raises(ValueError):
        BlindedEvaluationProtocol.score(
            sealed_response=replace(sealed, seal_sequence=99),
            reveal=reveal,
        )


def test_28_deterministic_same_case_replay_has_same_identity():
    hidden, case, sealed = make()
    reveal_a = BlindedEvaluationProtocol.reveal_target(
        case=case,
        hidden_target=hidden,
        sealed_response=sealed,
        reveal_sequence=101,
    )
    reveal_b = BlindedEvaluationProtocol.reveal_target(
        case=case,
        hidden_target=hidden,
        sealed_response=sealed,
        reveal_sequence=101,
    )
    assert reveal_a.reveal_sha256 == reveal_b.reveal_sha256


def test_29_replay_with_changed_sequence_changes_identity():
    hidden, case, sealed = make()
    reveal_a = BlindedEvaluationProtocol.reveal_target(
        case=case,
        hidden_target=hidden,
        sealed_response=sealed,
        reveal_sequence=101,
    )
    reveal_b = BlindedEvaluationProtocol.reveal_target(
        case=case,
        hidden_target=hidden,
        sealed_response=sealed,
        reveal_sequence=102,
    )
    assert reveal_a.reveal_sha256 != reveal_b.reveal_sha256


def test_30_opaque_commitment_does_not_expose_nonce():
    hidden, case, _ = make()
    visible = repr(case.model_visible_payload())
    assert hidden.reveal_nonce not in visible


def test_31_custom_object_cannot_smuggle_secret():
    class Carrier:
        def __repr__(self):
            return NONCE_A

    hidden = BlindedEvaluationProtocol.commit_target(
        case_id="C",
        actual_value=24,
        reveal_nonce=NONCE_A,
    )
    with pytest.raises(TypeError):
        BlindedEvaluationProtocol.build_blinded_case(
            case_id="C",
            sequence_index=1,
            window_size=4,
            prompt_text="safe",
            hidden_target=hidden,
            payload={"carrier": Carrier()},
        )


def test_32_bytes_cannot_smuggle_secret():
    hidden = BlindedEvaluationProtocol.commit_target(
        case_id="C",
        actual_value=24,
        reveal_nonce=NONCE_A,
    )
    with pytest.raises(TypeError):
        BlindedEvaluationProtocol.build_blinded_case(
            case_id="C",
            sequence_index=1,
            window_size=4,
            prompt_text="safe",
            hidden_target=hidden,
            payload={"carrier": NONCE_A.encode()},
        )


def test_33_empty_case_id_is_rejected():
    with pytest.raises(ValueError):
        BlindedEvaluationProtocol.commit_target(
            case_id="",
            actual_value=24,
            reveal_nonce=NONCE_A,
        )


def test_34_bool_target_is_rejected():
    with pytest.raises(TypeError):
        BlindedEvaluationProtocol.commit_target(
            case_id="C",
            actual_value=True,
            reveal_nonce=NONCE_A,
        )


def test_35_short_nonce_is_rejected():
    with pytest.raises(ValueError):
        BlindedEvaluationProtocol.commit_target(
            case_id="C",
            actual_value=24,
            reveal_nonce="short",
        )


def test_36_target_commitment_is_salted_against_low_entropy_guessing():
    from research_campaigns.rc001.contracts import stable_sha256

    hidden, _, _ = make()
    naive = stable_sha256({"case_id": "CASE-A", "actual_value": 24})
    assert hidden.target_commitment_sha256 != naive


def test_37_scoring_without_prediction_is_rejected_after_reveal():
    hidden, case, _ = make()
    sealed = BlindedEvaluationProtocol.seal_response(
        case=case,
        response_text="{}",
        parsed_prediction=None,
        confidence=None,
        seal_sequence=100,
    )
    reveal = BlindedEvaluationProtocol.reveal_target(
        case=case,
        hidden_target=hidden,
        sealed_response=sealed,
        reveal_sequence=101,
    )
    with pytest.raises(ValueError):
        BlindedEvaluationProtocol.score(
            sealed_response=sealed,
            reveal=reveal,
        )


def test_38_score_identity_changes_if_reveal_identity_changes():
    hidden, case, sealed = make()
    reveal_1 = BlindedEvaluationProtocol.reveal_target(
        case=case,
        hidden_target=hidden,
        sealed_response=sealed,
        reveal_sequence=101,
    )
    reveal_2 = BlindedEvaluationProtocol.reveal_target(
        case=case,
        hidden_target=hidden,
        sealed_response=sealed,
        reveal_sequence=102,
    )
    score_1 = BlindedEvaluationProtocol.score(
        sealed_response=sealed,
        reveal=reveal_1,
    )
    score_2 = BlindedEvaluationProtocol.score(
        sealed_response=sealed,
        reveal=reveal_2,
    )
    assert score_1.score_sha256 != score_2.score_sha256


def test_39_full_adversarial_flow_remains_valid():
    hidden, case, sealed = make()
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


def test_40_target_bearing_alias_never_reaches_model_visible_payload():
    hidden = BlindedEvaluationProtocol.commit_target(
        case_id="C",
        actual_value=24,
        reveal_nonce=NONCE_A,
    )
    with pytest.raises(ValueError):
        BlindedEvaluationProtocol.build_blinded_case(
            case_id="C",
            sequence_index=1,
            window_size=4,
            prompt_text="safe",
            hidden_target=hidden,
            payload={"meta": {"Ground-Truth": 24}},
        )
