from __future__ import annotations

import argparse
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any, Mapping

from .contracts import canonical_json, stable_sha256
from .r4_pilot import sha256_file, verify_pilot


SCHEMA = "rc001-r5-model-execution-v1"


@dataclass(frozen=True)
class ModelIdentity:
    provider: str
    model: str
    model_version: str
    interface: str
    decoding: Mapping[str, Any]
    notes: str = ""

    def payload(self) -> dict[str, Any]:
        return {
            "provider": self.provider,
            "model": self.model,
            "model_version": self.model_version,
            "interface": self.interface,
            "decoding": dict(self.decoding),
            "notes": self.notes,
        }

    def sha256(self) -> str:
        return stable_sha256(self.payload())


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows = []
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        item = json.loads(line)
        if not isinstance(item, dict):
            raise ValueError(f"{path}:{n} must be a JSON object.")
        rows.append(item)
    return rows


def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as f:
        for row in rows:
            f.write(canonical_json(row))
            f.write("\n")
    return sha256_file(path)


def prepare_execution_campaign(
    *,
    pilot_root: Path,
    output_root: Path,
    identity: ModelIdentity,
    max_cases: int | None = None,
) -> dict[str, Any]:
    verified = verify_pilot(output_root=pilot_root)
    public_path = pilot_root / "public" / "blinded_cases.jsonl"
    source_rows = _load_jsonl(public_path)

    if max_cases is not None:
        if max_cases <= 0:
            raise ValueError("max_cases must be positive.")
        source_rows = source_rows[:max_cases]

    model_hash = identity.sha256()
    execution_rows = []
    response_template = []

    for index, row in enumerate(source_rows, 1):
        execution_case_id = (
            f"RC001-R5-{model_hash[:12]}-{index:04d}-{row['case_id']}"
        )

        execution = {
            "execution_case_id": execution_case_id,
            "source_case_id": row["case_id"],
            "case_index": index,
            "prompt_text": row["prompt_text"],
            "prompt_sha256": row["prompt_sha256"],
            "target_commitment_sha256": row["target_commitment_sha256"],
            "model_identity_sha256": model_hash,
        }
        execution["execution_case_sha256"] = stable_sha256(execution)
        execution_rows.append(execution)

        response_template.append({
            "execution_case_id": execution_case_id,
            "source_case_id": row["case_id"],
            "raw_response_text": "",
            "acquired_at_utc": "",
            "acquisition_status": "pending",
            "attempt_number": 1,
            "metadata": {},
        })

    output_root.mkdir(parents=True, exist_ok=True)

    identity_path = output_root / "model_identity.json"
    identity_path.write_text(
        json.dumps(
            {**identity.payload(), "model_identity_sha256": model_hash},
            indent=2,
            sort_keys=True,
        ) + "\n",
        encoding="utf-8",
    )

    cases_path = output_root / "execution_cases.jsonl"
    cases_sha = _write_jsonl(cases_path, execution_rows)

    template_path = output_root / "response_import_template.jsonl"
    _write_jsonl(template_path, response_template)

    prompts = output_root / "prompts"
    prompts.mkdir(exist_ok=True)
    for row in execution_rows:
        (prompts / f"{row['execution_case_id']}.txt").write_text(
            row["prompt_text"], encoding="utf-8"
        )

    manifest_core = {
        "schema": SCHEMA,
        "campaign_id": "RC001",
        "stage": "R5",
        "pilot_manifest_sha256": verified["manifest_sha256"],
        "pilot_public_cases_sha256": verified["public_cases_sha256"],
        "model_identity": identity.payload(),
        "model_identity_sha256": model_hash,
        "case_count": len(execution_rows),
        "execution_cases_sha256": cases_sha,
        "policy": {
            "raw_response_preservation": True,
            "scientific_answer_repair_allowed": False,
            "automatic_retry_on_parse_failure": False,
            "target_reveal_before_response_seal": False,
            "one_final_response_per_case": True,
        },
    }
    manifest = {
        **manifest_core,
        "manifest_sha256": stable_sha256(manifest_core),
    }
    manifest_path = output_root / "execution_manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    return {
        "case_count": len(execution_rows),
        "manifest_path": str(manifest_path),
        "execution_cases_path": str(cases_path),
        "response_template_path": str(template_path),
        "manifest_sha256": manifest["manifest_sha256"],
    }


def cli() -> int:
    parser = argparse.ArgumentParser(
        description="RC001 R5 controlled model-execution campaign."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("prepare")
    p.add_argument("--pilot-root", required=True)
    p.add_argument("--output-root", required=True)
    p.add_argument("--provider", required=True)
    p.add_argument("--model", required=True)
    p.add_argument("--model-version", required=True)
    p.add_argument("--interface", required=True)
    p.add_argument("--decoding-json", default="{}")
    p.add_argument("--notes", default="")
    p.add_argument("--max-cases", type=int)

    args = parser.parse_args()

    if args.command == "prepare":
        identity = ModelIdentity(
            provider=args.provider,
            model=args.model,
            model_version=args.model_version,
            interface=args.interface,
            decoding=json.loads(args.decoding_json),
            notes=args.notes,
        )
        result = prepare_execution_campaign(
            pilot_root=Path(args.pilot_root),
            output_root=Path(args.output_root),
            identity=identity,
            max_cases=args.max_cases,
        )
        print(json.dumps(result, indent=2, sort_keys=True))
        print("PASS - RC001 R5 execution campaign prepared.")
        return 0

    raise AssertionError("unreachable")


if __name__ == "__main__":
    raise SystemExit(cli())
