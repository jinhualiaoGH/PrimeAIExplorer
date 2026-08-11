from pathlib import Path
import json
import pytest

from research_campaigns.rc001.r4_pilot import (
    build_canonical_exp000001_pilot,
    initialize_secret,
)
from research_campaigns.rc001.r5_execution import (
    ModelIdentity,
    prepare_execution_campaign,
)
from research_campaigns.rc001.r5_response_sealing import (
    _parse_exact_response,
    initialize_acquisition_ledger,
    record_response,
    seal_responses,
    verify_sealed_bundle,
)


def setup_execution(tmp_path: Path, cases=5):
    secret = tmp_path / "secret.bin"
    initialize_secret(secret)
    pilot = tmp_path / "pilot"
    build_canonical_exp000001_pilot(
        output_root=pilot,
        secret_file=secret,
    )
    execution = tmp_path / "execution"
    prepare_execution_campaign(
        pilot_root=pilot,
        output_root=execution,
        identity=ModelIdentity(
            provider="OpenAI",
            model="GPT-5.6 Sol",
            model_version="GPT-5.6 Sol",
            interface="manual-chatgpt-ui",
            decoding={},
        ),
        max_cases=cases,
    )
    ledger = tmp_path / "ledger.jsonl"
    initialize_acquisition_ledger(
        execution_root=execution,
        ledger_path=ledger,
    )
    return execution, ledger


def response_file(tmp_path: Path, text=None):
    p = tmp_path / "response.txt"
    p.write_text(
        text or '{"prediction":6,"confidence":42,"explanation":"fixture"}',
        encoding="utf-8",
    )
    return p


def test_01_parse_exact_json():
    r = _parse_exact_response(
        '{"prediction":6,"confidence":42,"explanation":"x"}'
    )
    assert r["parse_status"] == "parsed"
    assert r["parsed_prediction"] == 6


def test_02_malformed_response_stays_unparsed():
    r = _parse_exact_response("answer is 6")
    assert r["parse_status"] == "unparsed"
    assert r["parsed_prediction"] is None


def test_03_ledger_initializes_pending(tmp_path):
    execution, ledger = setup_execution(tmp_path, 3)
    rows = [
        json.loads(x)
        for x in ledger.read_text(encoding="utf-8").splitlines()
    ]
    assert len(rows) == 3
    assert all(x["acquisition_status"] == "pending" for x in rows)


def test_04_record_response(tmp_path):
    execution, ledger = setup_execution(tmp_path, 1)
    result = record_response(
        execution_root=execution,
        ledger_path=ledger,
        case_number=1,
        response_file=response_file(tmp_path),
    )
    assert len(result["raw_response_sha256"]) == 64


def test_05_record_refuses_overwrite(tmp_path):
    execution, ledger = setup_execution(tmp_path, 1)
    p = response_file(tmp_path)
    record_response(
        execution_root=execution,
        ledger_path=ledger,
        case_number=1,
        response_file=p,
    )
    with pytest.raises(ValueError):
        record_response(
            execution_root=execution,
            ledger_path=ledger,
            case_number=1,
            response_file=p,
        )


def test_06_incomplete_seal_rejected(tmp_path):
    execution, ledger = setup_execution(tmp_path, 2)
    record_response(
        execution_root=execution,
        ledger_path=ledger,
        case_number=1,
        response_file=response_file(tmp_path),
    )
    with pytest.raises(ValueError):
        seal_responses(
            execution_root=execution,
            ledger_path=ledger,
            sealed_root=tmp_path / "sealed",
        )


def test_07_five_response_seal(tmp_path):
    execution, ledger = setup_execution(tmp_path, 5)
    for i in range(1, 6):
        p = tmp_path / f"r{i}.txt"
        p.write_text(
            f'{{"prediction":{2*i},"confidence":50,"explanation":"x"}}',
            encoding="utf-8",
        )
        record_response(
            execution_root=execution,
            ledger_path=ledger,
            case_number=i,
            response_file=p,
        )
    result = seal_responses(
        execution_root=execution,
        ledger_path=ledger,
        sealed_root=tmp_path / "sealed",
    )
    assert result["case_count"] == 5


def test_08_sealed_bundle_verifies(tmp_path):
    execution, ledger = setup_execution(tmp_path, 1)
    record_response(
        execution_root=execution,
        ledger_path=ledger,
        case_number=1,
        response_file=response_file(tmp_path),
    )
    sealed = tmp_path / "sealed"
    seal_responses(
        execution_root=execution,
        ledger_path=ledger,
        sealed_root=sealed,
    )
    result = verify_sealed_bundle(sealed_root=sealed)
    assert result["verified"] is True
    assert result["target_revealed"] is False


def test_09_tamper_detected(tmp_path):
    execution, ledger = setup_execution(tmp_path, 1)
    record_response(
        execution_root=execution,
        ledger_path=ledger,
        case_number=1,
        response_file=response_file(tmp_path),
    )
    sealed = tmp_path / "sealed"
    seal_responses(
        execution_root=execution,
        ledger_path=ledger,
        sealed_root=sealed,
    )
    p = sealed / "sealed_responses.jsonl"
    p.write_text(p.read_text(encoding="utf-8") + " ", encoding="utf-8")
    with pytest.raises(ValueError):
        verify_sealed_bundle(sealed_root=sealed)


def test_10_raw_response_preserved(tmp_path):
    execution, ledger = setup_execution(tmp_path, 1)
    raw = '  {"prediction":6,"confidence":42,"explanation":"x"}\n'
    p = response_file(tmp_path, raw)
    record_response(
        execution_root=execution,
        ledger_path=ledger,
        case_number=1,
        response_file=p,
    )
    sealed = tmp_path / "sealed"
    seal_responses(
        execution_root=execution,
        ledger_path=ledger,
        sealed_root=sealed,
    )
    row = json.loads(
        (sealed / "raw_responses.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()[0]
    )
    assert row["raw_response_text"] == raw


def test_11_seal_manifest_is_pre_reveal(tmp_path):
    execution, ledger = setup_execution(tmp_path, 1)
    record_response(
        execution_root=execution,
        ledger_path=ledger,
        case_number=1,
        response_file=response_file(tmp_path),
    )
    sealed = tmp_path / "sealed"
    seal_responses(
        execution_root=execution,
        ledger_path=ledger,
        sealed_root=sealed,
    )
    manifest = json.loads(
        (sealed / "seal_manifest.json").read_text(encoding="utf-8")
    )
    assert manifest["target_revealed"] is False
    assert manifest["scientific_answer_repair_performed"] is False


def test_12_case_order_controls_seal_sequence(tmp_path):
    execution, ledger = setup_execution(tmp_path, 2)
    for i in (1, 2):
        p = tmp_path / f"r{i}.txt"
        p.write_text(
            '{"prediction":6,"confidence":42,"explanation":"x"}',
            encoding="utf-8",
        )
        record_response(
            execution_root=execution,
            ledger_path=ledger,
            case_number=i,
            response_file=p,
        )
    sealed = tmp_path / "sealed"
    seal_responses(
        execution_root=execution,
        ledger_path=ledger,
        sealed_root=sealed,
    )
    rows = [
        json.loads(x)
        for x in (sealed / "sealed_responses.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
    ]
    assert [x["seal_sequence"] for x in rows] == [1, 2]
