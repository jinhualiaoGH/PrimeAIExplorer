import json

import pytest

from research_campaigns.rc001.r6_blinded_evaluation import (
    evaluate_response,
    load_blinded_response,
)


def write_payload(tmp_path, payload):
    path = tmp_path / "sealed.json"
    path.write_text(
        json.dumps(payload),
        encoding="utf-8",
    )
    return path


def test_loads_identity_free_response(tmp_path):
    path = write_payload(
        tmp_path,
        {
            "blind_id": "B001",
            "case_id": "CASE-001",
            "response": 42,
        },
    )

    result = load_blinded_response(path)

    assert result.blind_id == "B001"
    assert result.case_id == "CASE-001"
    assert result.response == 42
    assert len(result.source_sha256) == 64


@pytest.mark.parametrize(
    "identity_key",
    [
        "provider",
        "provider_id",
        "provider_name",
        "model",
        "model_id",
        "model_name",
    ],
)
def test_rejects_identity_leakage(
    tmp_path,
    identity_key,
):
    path = write_payload(
        tmp_path,
        {
            "blind_id": "B001",
            "case_id": "CASE-001",
            "response": {
                "answer": 42,
                identity_key: "SECRET",
            },
        },
    )

    with pytest.raises(
        ValueError,
        match="identity leaked",
    ):
        load_blinded_response(path)


def test_exact_evaluation_is_deterministic(tmp_path):
    path = write_payload(
        tmp_path,
        {
            "blind_id": "B001",
            "case_id": "CASE-001",
            "response": 42,
        },
    )

    blinded = load_blinded_response(path)

    a = evaluate_response(
        blinded,
        expected_answer=42,
    )

    b = evaluate_response(
        blinded,
        expected_answer=42,
    )

    assert a == b
    assert a.passed is True
    assert a.score == 1.0
    assert len(a.evidence_sha256) == 64


def test_wrong_answer_fails(tmp_path):
    path = write_payload(
        tmp_path,
        {
            "blind_id": "B002",
            "case_id": "CASE-002",
            "response": 41,
        },
    )

    blinded = load_blinded_response(path)

    result = evaluate_response(
        blinded,
        expected_answer=42,
    )

    assert result.passed is False
    assert result.score == 0.0
