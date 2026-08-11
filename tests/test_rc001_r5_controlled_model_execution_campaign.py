from pathlib import Path
import json

from research_campaigns.rc001.r4_pilot import (
    build_canonical_exp000001_pilot,
    initialize_secret,
)
from research_campaigns.rc001.r5_execution import (
    ModelIdentity,
    prepare_execution_campaign,
)


def make_pilot(tmp_path: Path):
    secret = tmp_path / "secret.bin"
    initialize_secret(secret)
    pilot = tmp_path / "pilot"
    build_canonical_exp000001_pilot(
        output_root=pilot,
        secret_file=secret,
    )
    return pilot


def identity():
    return ModelIdentity(
        provider="fixture",
        model="fixture-model",
        model_version="fixture-version",
        interface="manual",
        decoding={"temperature": 0},
    )


def test_01_identity_is_deterministic():
    assert identity().sha256() == identity().sha256()


def test_02_prepare_five_case_campaign(tmp_path):
    pilot = make_pilot(tmp_path)
    output = tmp_path / "execution"
    result = prepare_execution_campaign(
        pilot_root=pilot,
        output_root=output,
        identity=identity(),
        max_cases=5,
    )
    assert result["case_count"] == 5


def test_03_prepare_full_campaign(tmp_path):
    pilot = make_pilot(tmp_path)
    output = tmp_path / "execution"
    result = prepare_execution_campaign(
        pilot_root=pilot,
        output_root=output,
        identity=identity(),
    )
    assert result["case_count"] == 100


def test_04_no_hidden_target_fields(tmp_path):
    pilot = make_pilot(tmp_path)
    output = tmp_path / "execution"
    prepare_execution_campaign(
        pilot_root=pilot,
        output_root=output,
        identity=identity(),
        max_cases=5,
    )
    text = (output / "execution_cases.jsonl").read_text(encoding="utf-8")
    assert '"actual_value"' not in text
    assert '"reveal_nonce"' not in text


def test_05_policy_blocks_preseal_reveal(tmp_path):
    pilot = make_pilot(tmp_path)
    output = tmp_path / "execution"
    prepare_execution_campaign(
        pilot_root=pilot,
        output_root=output,
        identity=identity(),
        max_cases=5,
    )
    manifest = json.loads(
        (output / "execution_manifest.json").read_text(encoding="utf-8")
    )
    assert manifest["policy"]["target_reveal_before_response_seal"] is False


def test_06_policy_disables_answer_repair(tmp_path):
    pilot = make_pilot(tmp_path)
    output = tmp_path / "execution"
    prepare_execution_campaign(
        pilot_root=pilot,
        output_root=output,
        identity=identity(),
        max_cases=5,
    )
    manifest = json.loads(
        (output / "execution_manifest.json").read_text(encoding="utf-8")
    )
    assert manifest["policy"]["scientific_answer_repair_allowed"] is False


def test_07_response_template_pending(tmp_path):
    pilot = make_pilot(tmp_path)
    output = tmp_path / "execution"
    prepare_execution_campaign(
        pilot_root=pilot,
        output_root=output,
        identity=identity(),
        max_cases=2,
    )
    rows = [
        json.loads(x)
        for x in (output / "response_import_template.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
    ]
    assert len(rows) == 2
    assert all(x["acquisition_status"] == "pending" for x in rows)


def test_08_execution_ids_unique(tmp_path):
    pilot = make_pilot(tmp_path)
    output = tmp_path / "execution"
    prepare_execution_campaign(
        pilot_root=pilot,
        output_root=output,
        identity=identity(),
        max_cases=10,
    )
    rows = [
        json.loads(x)
        for x in (output / "execution_cases.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
    ]
    ids = [x["execution_case_id"] for x in rows]
    assert len(ids) == len(set(ids)) == 10
