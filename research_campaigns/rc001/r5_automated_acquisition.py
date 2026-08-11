from __future__ import annotations

import argparse
from dataclasses import asdict
from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any, Callable

from ai_gateway.providers import (
    AnthropicProvider,
    GeminiProvider,
    OpenAIProvider,
    ProviderAdapter,
    ProviderError,
    ProviderRequest,
)
from .r4_pilot import sha256_file
from .r5_response_sealing import (
    _load_jsonl,
    _write_jsonl,
    record_response,
    seal_responses,
    verify_sealed_bundle,
)

SCHEMA = "rc001-r5-automated-blinded-acquisition-v1"


_PROVIDER_FACTORIES: dict[str, Callable[[], ProviderAdapter]] = {
    "openai": OpenAIProvider,
    "anthropic": AnthropicProvider,
    "gemini": GeminiProvider,
}


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def create_provider(provider_name: str) -> ProviderAdapter:
    key = provider_name.strip().lower()
    try:
        factory = _PROVIDER_FACTORIES[key]
    except KeyError as exc:
        raise ValueError(
            f"Unsupported provider {provider_name!r}; "
            f"expected one of {sorted(_PROVIDER_FACTORIES)}."
        ) from exc
    return factory()


def provider_health(
    *,
    provider_name: str,
    live: bool = False,
    provider: ProviderAdapter | None = None,
) -> dict[str, Any]:
    adapter = provider or create_provider(provider_name)
    result = adapter.health(live=live)
    if not isinstance(result, dict):
        raise TypeError("Provider health() must return a dictionary.")
    return {
        "provider": provider_name.strip().lower(),
        "live": live,
        "health": result,
    }


def _read_execution_manifest(execution_root: Path) -> dict[str, Any]:
    path = execution_root / "execution_manifest.json"
    if not path.exists():
        raise FileNotFoundError(f"Execution manifest not found: {path}")
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("Execution manifest must be a JSON object.")
    return payload


def _validate_execution_ledger(
    *,
    execution_root: Path,
    ledger_path: Path,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, Any]]:
    cases = _load_jsonl(execution_root / "execution_cases.jsonl")
    ledger = _load_jsonl(ledger_path)
    manifest = _read_execution_manifest(execution_root)

    if len(cases) != len(ledger):
        raise ValueError("Ledger/execution case count mismatch.")

    if manifest.get("case_count") != len(cases):
        raise ValueError("Execution manifest case count mismatch.")

    for index, (case, row) in enumerate(zip(cases, ledger), 1):
        if row.get("execution_case_id") != case.get("execution_case_id"):
            raise ValueError(
                f"Ledger execution_case_id mismatch at case {index}."
            )
        if row.get("source_case_id") != case.get("source_case_id"):
            raise ValueError(
                f"Ledger source_case_id mismatch at case {index}."
            )

    return cases, ledger, manifest


def acquire_responses(
    *,
    execution_root: Path,
    ledger_path: Path,
    provider_name: str,
    provider_model: str,
    raw_root: Path,
    max_cases: int | None = None,
    temperature: float | None = None,
    max_output_tokens: int | None = None,
    seed: int | None = None,
    json_mode: bool = True,
    provider: ProviderAdapter | None = None,
    stop_on_provider_error: bool = True,
) -> dict[str, Any]:
    if not provider_model.strip():
        raise ValueError("provider_model must be non-empty.")
    if max_cases is not None and max_cases <= 0:
        raise ValueError("max_cases must be positive.")

    cases, ledger, manifest = _validate_execution_ledger(
        execution_root=execution_root,
        ledger_path=ledger_path,
    )

    key = provider_name.strip().lower()
    adapter = provider or create_provider(key)

    raw_root.mkdir(parents=True, exist_ok=True)
    run_events_path = raw_root / "acquisition_events.jsonl"

    events: list[dict[str, Any]] = []
    completed = 0
    skipped_completed = 0
    provider_errors = 0

    for case_number, (case, ledger_row) in enumerate(
        zip(cases, ledger), start=1
    ):
        if ledger_row.get("acquisition_status") == "completed":
            skipped_completed += 1
            continue

        if max_cases is not None and completed >= max_cases:
            break

        request = ProviderRequest(
            model=provider_model,
            prompt=case["prompt_text"],
            system_prompt=None,
            temperature=temperature,
            max_output_tokens=max_output_tokens,
            seed=seed,
            json_mode=json_mode,
            metadata={
                "campaign_id": "RC001",
                "stage": "R5",
                "execution_case_id": case["execution_case_id"],
                "source_case_id": case["source_case_id"],
                "prompt_sha256": case["prompt_sha256"],
                "execution_manifest_sha256": manifest["manifest_sha256"],
            },
        )

        started_at = utc_now_iso()

        try:
            response = adapter.invoke(request)
        except ProviderError as exc:
            provider_errors += 1
            event = {
                "event": "provider_error",
                "case_number": case_number,
                "execution_case_id": case["execution_case_id"],
                "source_case_id": case["source_case_id"],
                "provider": key,
                "provider_model_requested": provider_model,
                "started_at_utc": started_at,
                "failed_at_utc": utc_now_iso(),
                "error_type": type(exc).__name__,
                "error_message": str(exc),
                "status_code": exc.status_code,
                "retryable": exc.retryable,
            }
            events.append(event)
            _write_jsonl(run_events_path, events)
            if stop_on_provider_error:
                raise
            continue

        if not isinstance(response.text, str) or response.text == "":
            raise ValueError(
                f"Provider returned empty response text for case {case_number}."
            )

        response_file = raw_root / f"case_{case_number:04d}.txt"
        response_file.write_text(
            response.text,
            encoding="utf-8",
            newline="",
        )

        response_metadata = {
            "acquisition": "automated-ai-gateway",
            "provider_requested": key,
            "provider_reported": response.provider,
            "provider_model_requested": provider_model,
            "provider_model_reported": response.model,
            "request_id": response.request_id,
            "finish_reason": response.finish_reason,
            "input_tokens": response.input_tokens,
            "output_tokens": response.output_tokens,
            "total_tokens": response.total_tokens,
            "provider_metadata": dict(response.provider_metadata),
            "json_mode_requested": json_mode,
            "temperature_requested": temperature,
            "max_output_tokens_requested": max_output_tokens,
            "seed_requested": seed,
            "started_at_utc": started_at,
            "completed_at_utc": utc_now_iso(),
        }

        record = record_response(
            execution_root=execution_root,
            ledger_path=ledger_path,
            case_number=case_number,
            response_file=response_file,
            metadata_json=json.dumps(
                response_metadata,
                separators=(",", ":"),
                sort_keys=True,
            ),
        )

        events.append(
            {
                "event": "response_recorded",
                "case_number": case_number,
                "execution_case_id": case["execution_case_id"],
                "source_case_id": case["source_case_id"],
                "provider": response.provider,
                "model": response.model,
                "request_id": response.request_id,
                "raw_response_file": str(response_file),
                "raw_response_sha256": record["raw_response_sha256"],
                "recorded_at_utc": utc_now_iso(),
            }
        )
        _write_jsonl(run_events_path, events)
        completed += 1

    final_ledger = _load_jsonl(ledger_path)
    total_completed = sum(
        row.get("acquisition_status") == "completed"
        for row in final_ledger
    )
    total_pending = len(final_ledger) - total_completed

    return {
        "schema": SCHEMA,
        "provider": key,
        "provider_model": provider_model,
        "completed_this_run": completed,
        "completed_total": total_completed,
        "pending_total": total_pending,
        "skipped_completed": skipped_completed,
        "provider_errors": provider_errors,
        "ledger_sha256": sha256_file(ledger_path),
        "events_path": str(run_events_path),
    }


def acquire_and_seal(
    *,
    execution_root: Path,
    ledger_path: Path,
    provider_name: str,
    provider_model: str,
    raw_root: Path,
    sealed_root: Path,
    max_cases: int | None = None,
    temperature: float | None = None,
    max_output_tokens: int | None = None,
    seed: int | None = None,
    json_mode: bool = True,
    provider: ProviderAdapter | None = None,
) -> dict[str, Any]:
    acquisition = acquire_responses(
        execution_root=execution_root,
        ledger_path=ledger_path,
        provider_name=provider_name,
        provider_model=provider_model,
        raw_root=raw_root,
        max_cases=max_cases,
        temperature=temperature,
        max_output_tokens=max_output_tokens,
        seed=seed,
        json_mode=json_mode,
        provider=provider,
    )

    if acquisition["pending_total"] != 0:
        return {
            "acquisition": acquisition,
            "sealed": False,
            "reason": "pending_responses_remain",
        }

    seal = seal_responses(
        execution_root=execution_root,
        ledger_path=ledger_path,
        sealed_root=sealed_root,
    )
    verified = verify_sealed_bundle(sealed_root=sealed_root)

    return {
        "acquisition": acquisition,
        "sealed": True,
        "seal": seal,
        "verification": verified,
    }


def cli() -> int:
    parser = argparse.ArgumentParser(
        description="RC001 R5.2 automated blinded model acquisition."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_health = sub.add_parser("health")
    p_health.add_argument(
        "--provider",
        required=True,
        choices=sorted(_PROVIDER_FACTORIES),
    )
    p_health.add_argument("--live", action="store_true")

    p_acquire = sub.add_parser("acquire")
    p_acquire.add_argument("--execution-root", required=True)
    p_acquire.add_argument("--ledger", required=True)
    p_acquire.add_argument(
        "--provider",
        required=True,
        choices=sorted(_PROVIDER_FACTORIES),
    )
    p_acquire.add_argument("--model", required=True)
    p_acquire.add_argument("--raw-root", required=True)
    p_acquire.add_argument("--max-cases", type=int)
    p_acquire.add_argument("--temperature", type=float)
    p_acquire.add_argument("--max-output-tokens", type=int)
    p_acquire.add_argument("--seed", type=int)
    p_acquire.add_argument(
        "--json-mode",
        action=argparse.BooleanOptionalAction,
        default=True,
    )

    p_auto = sub.add_parser("acquire-and-seal")
    p_auto.add_argument("--execution-root", required=True)
    p_auto.add_argument("--ledger", required=True)
    p_auto.add_argument(
        "--provider",
        required=True,
        choices=sorted(_PROVIDER_FACTORIES),
    )
    p_auto.add_argument("--model", required=True)
    p_auto.add_argument("--raw-root", required=True)
    p_auto.add_argument("--sealed-root", required=True)
    p_auto.add_argument("--max-cases", type=int)
    p_auto.add_argument("--temperature", type=float)
    p_auto.add_argument("--max-output-tokens", type=int)
    p_auto.add_argument("--seed", type=int)
    p_auto.add_argument(
        "--json-mode",
        action=argparse.BooleanOptionalAction,
        default=True,
    )

    args = parser.parse_args()

    if args.command == "health":
        result = provider_health(
            provider_name=args.provider,
            live=args.live,
        )

    elif args.command == "acquire":
        result = acquire_responses(
            execution_root=Path(args.execution_root),
            ledger_path=Path(args.ledger),
            provider_name=args.provider,
            provider_model=args.model,
            raw_root=Path(args.raw_root),
            max_cases=args.max_cases,
            temperature=args.temperature,
            max_output_tokens=args.max_output_tokens,
            seed=args.seed,
            json_mode=args.json_mode,
        )

    elif args.command == "acquire-and-seal":
        result = acquire_and_seal(
            execution_root=Path(args.execution_root),
            ledger_path=Path(args.ledger),
            provider_name=args.provider,
            provider_model=args.model,
            raw_root=Path(args.raw_root),
            sealed_root=Path(args.sealed_root),
            max_cases=args.max_cases,
            temperature=args.temperature,
            max_output_tokens=args.max_output_tokens,
            seed=args.seed,
            json_mode=args.json_mode,
        )

    else:
        raise AssertionError("unreachable")

    print(json.dumps(result, indent=2, sort_keys=True))
    print(f"PASS - RC001 R5.2 {args.command} completed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(cli())
