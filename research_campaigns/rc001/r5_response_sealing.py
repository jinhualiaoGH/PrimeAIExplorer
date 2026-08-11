from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any

from .contracts import canonical_json, stable_sha256
from .r4_pilot import sha256_file


SCHEMA = "rc001-r5-response-sealing-v1"


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        item = json.loads(line)
        if not isinstance(item, dict):
            raise ValueError(f"{path}:{n} must contain a JSON object.")
        rows.append(item)
    return rows


def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as f:
        for row in rows:
            f.write(canonical_json(row))
            f.write("\n")
    return sha256_file(path)


def _parse_exact_response(raw: str) -> dict[str, Any]:
    result = {
        "parse_status": "unparsed",
        "parsed_prediction": None,
        "parsed_confidence": None,
        "parsed_explanation": None,
    }
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError:
        return result

    if not isinstance(payload, dict):
        return result

    prediction = payload.get("prediction")
    confidence = payload.get("confidence")
    explanation = payload.get("explanation")

    valid_prediction = (
        isinstance(prediction, int) and not isinstance(prediction, bool)
    )
    valid_confidence = (
        isinstance(confidence, int)
        and not isinstance(confidence, bool)
        and 0 <= confidence <= 100
    )
    valid_explanation = isinstance(explanation, str)

    if valid_prediction and valid_confidence and valid_explanation:
        result.update(
            {
                "parse_status": "parsed",
                "parsed_prediction": prediction,
                "parsed_confidence": confidence,
                "parsed_explanation": explanation,
            }
        )
    return result


def initialize_acquisition_ledger(
    *,
    execution_root: Path,
    ledger_path: Path,
) -> dict[str, Any]:
    cases = _load_jsonl(execution_root / "execution_cases.jsonl")
    if not cases:
        raise ValueError("Execution campaign contains no cases.")

    rows = []
    for case in cases:
        rows.append(
            {
                "execution_case_id": case["execution_case_id"],
                "source_case_id": case["source_case_id"],
                "acquisition_status": "pending",
                "acquired_at_utc": "",
                "attempt_number": 1,
                "raw_response_text": "",
                "metadata": {},
            }
        )

    digest = _write_jsonl(ledger_path, rows)
    return {
        "case_count": len(rows),
        "ledger_path": str(ledger_path),
        "ledger_sha256": digest,
    }


def record_response(
    *,
    execution_root: Path,
    ledger_path: Path,
    case_number: int,
    response_file: Path,
    metadata_json: str = "{}",
) -> dict[str, Any]:
    cases = _load_jsonl(execution_root / "execution_cases.jsonl")
    ledger = _load_jsonl(ledger_path)

    if len(cases) != len(ledger):
        raise ValueError("Ledger/execution case count mismatch.")
    if not 1 <= case_number <= len(cases):
        raise ValueError("case_number is out of range.")

    index = case_number - 1
    case = cases[index]
    row = ledger[index]

    if row["execution_case_id"] != case["execution_case_id"]:
        raise ValueError("Ledger execution-case ordering mismatch.")
    if row["acquisition_status"] == "completed":
        raise ValueError("Response is already recorded; overwrite refused.")

    raw = response_file.read_text(encoding="utf-8")
    if raw == "":
        raise ValueError("Raw response file is empty.")

    metadata = json.loads(metadata_json)
    if not isinstance(metadata, dict):
        raise ValueError("metadata-json must decode to an object.")

    ledger[index] = {
        "execution_case_id": case["execution_case_id"],
        "source_case_id": case["source_case_id"],
        "acquisition_status": "completed",
        "acquired_at_utc": datetime.now(timezone.utc).isoformat(),
        "attempt_number": 1,
        "raw_response_text": raw,
        "metadata": metadata,
    }

    digest = _write_jsonl(ledger_path, ledger)
    return {
        "case_number": case_number,
        "execution_case_id": case["execution_case_id"],
        "raw_response_sha256": stable_sha256(
            {
                "execution_case_id": case["execution_case_id"],
                "raw_response_text": raw,
            }
        ),
        "ledger_sha256": digest,
    }


def seal_responses(
    *,
    execution_root: Path,
    ledger_path: Path,
    sealed_root: Path,
) -> dict[str, Any]:
    execution_manifest_path = execution_root / "execution_manifest.json"
    execution_manifest = json.loads(
        execution_manifest_path.read_text(encoding="utf-8")
    )
    cases = _load_jsonl(execution_root / "execution_cases.jsonl")
    ledger = _load_jsonl(ledger_path)

    if len(cases) != len(ledger):
        raise ValueError("Ledger/execution case count mismatch.")

    sealed_rows: list[dict[str, Any]] = []
    raw_rows: list[dict[str, Any]] = []

    for sequence, (case, row) in enumerate(zip(cases, ledger), 1):
        if row["execution_case_id"] != case["execution_case_id"]:
            raise ValueError("Ledger execution_case_id mismatch.")
        if row["source_case_id"] != case["source_case_id"]:
            raise ValueError("Ledger source_case_id mismatch.")
        if row["acquisition_status"] != "completed":
            raise ValueError(
                f"Case {sequence} is not completed; sealing refused."
            )
        raw = row["raw_response_text"]
        if not isinstance(raw, str) or raw == "":
            raise ValueError("Completed response lacks raw response text.")

        parsed = _parse_exact_response(raw)
        response_sha = stable_sha256(
            {
                "execution_case_id": case["execution_case_id"],
                "source_case_id": case["source_case_id"],
                "prompt_sha256": case["prompt_sha256"],
                "raw_response_text": raw,
            }
        )

        raw_rows.append(dict(row))
        sealed_rows.append(
            {
                "execution_case_id": case["execution_case_id"],
                "source_case_id": case["source_case_id"],
                "prompt_sha256": case["prompt_sha256"],
                "target_commitment_sha256": case[
                    "target_commitment_sha256"
                ],
                "seal_sequence": sequence,
                "response_sha256": response_sha,
                **parsed,
            }
        )

    sealed_root.mkdir(parents=True, exist_ok=True)
    raw_path = sealed_root / "raw_responses.jsonl"
    sealed_path = sealed_root / "sealed_responses.jsonl"

    raw_sha = _write_jsonl(raw_path, raw_rows)
    sealed_sha = _write_jsonl(sealed_path, sealed_rows)

    manifest_core = {
        "schema": SCHEMA,
        "execution_manifest_sha256": execution_manifest["manifest_sha256"],
        "case_count": len(sealed_rows),
        "raw_responses_sha256": raw_sha,
        "sealed_responses_sha256": sealed_sha,
        "target_revealed": False,
        "scientific_answer_repair_performed": False,
    }
    manifest = {
        **manifest_core,
        "seal_manifest_sha256": stable_sha256(manifest_core),
    }

    manifest_path = sealed_root / "seal_manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )

    return {
        "case_count": len(sealed_rows),
        "seal_manifest_path": str(manifest_path),
        "seal_manifest_sha256": manifest["seal_manifest_sha256"],
        "target_revealed": False,
    }


def verify_sealed_bundle(*, sealed_root: Path) -> dict[str, Any]:
    manifest = json.loads(
        (sealed_root / "seal_manifest.json").read_text(encoding="utf-8")
    )
    core = dict(manifest)
    expected = core.pop("seal_manifest_sha256")
    if stable_sha256(core) != expected:
        raise ValueError("Seal manifest hash mismatch.")

    raw_path = sealed_root / "raw_responses.jsonl"
    sealed_path = sealed_root / "sealed_responses.jsonl"
    if sha256_file(raw_path) != manifest["raw_responses_sha256"]:
        raise ValueError("Raw response hash mismatch.")
    if sha256_file(sealed_path) != manifest["sealed_responses_sha256"]:
        raise ValueError("Sealed response hash mismatch.")

    rows = _load_jsonl(sealed_path)
    if len(rows) != manifest["case_count"]:
        raise ValueError("Sealed case count mismatch.")
    if manifest["target_revealed"] is not False:
        raise ValueError("R5 bundle must remain pre-reveal.")
    if manifest["scientific_answer_repair_performed"] is not False:
        raise ValueError("Scientific answer repair must remain false.")

    expected_seq = list(range(1, len(rows) + 1))
    if [row["seal_sequence"] for row in rows] != expected_seq:
        raise ValueError("Seal sequence continuity failure.")

    return {
        "verified": True,
        "case_count": len(rows),
        "target_revealed": False,
        "seal_manifest_sha256": expected,
    }


def cli() -> int:
    parser = argparse.ArgumentParser(
        description="RC001 R5.1 response acquisition and sealing."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init-ledger")
    p_init.add_argument("--execution-root", required=True)
    p_init.add_argument("--ledger", required=True)

    p_record = sub.add_parser("record")
    p_record.add_argument("--execution-root", required=True)
    p_record.add_argument("--ledger", required=True)
    p_record.add_argument("--case-number", type=int, required=True)
    p_record.add_argument("--response-file", required=True)
    p_record.add_argument("--metadata-json", default="{}")

    p_seal = sub.add_parser("seal")
    p_seal.add_argument("--execution-root", required=True)
    p_seal.add_argument("--ledger", required=True)
    p_seal.add_argument("--sealed-root", required=True)

    p_verify = sub.add_parser("verify")
    p_verify.add_argument("--sealed-root", required=True)

    args = parser.parse_args()

    if args.command == "init-ledger":
        result = initialize_acquisition_ledger(
            execution_root=Path(args.execution_root),
            ledger_path=Path(args.ledger),
        )
    elif args.command == "record":
        result = record_response(
            execution_root=Path(args.execution_root),
            ledger_path=Path(args.ledger),
            case_number=args.case_number,
            response_file=Path(args.response_file),
            metadata_json=args.metadata_json,
        )
    elif args.command == "seal":
        result = seal_responses(
            execution_root=Path(args.execution_root),
            ledger_path=Path(args.ledger),
            sealed_root=Path(args.sealed_root),
        )
    elif args.command == "verify":
        result = verify_sealed_bundle(
            sealed_root=Path(args.sealed_root),
        )
    else:
        raise AssertionError("unreachable")

    print(json.dumps(result, indent=2, sort_keys=True))
    print(f"PASS - RC001 R5.1 {args.command} completed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(cli())
