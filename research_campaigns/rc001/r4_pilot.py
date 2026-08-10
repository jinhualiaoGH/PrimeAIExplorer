from __future__ import annotations

import argparse
import csv
from dataclasses import asdict
from hashlib import sha256
import hmac
import json
from pathlib import Path
import random
import secrets
from typing import Iterable, Sequence

from .contracts import canonical_json, stable_sha256
from .protocol import BlindedEvaluationProtocol


DEFAULT_WINDOWS = (4, 8, 16, 32, 64)
DEFAULT_ANCHORS = 20
DEFAULT_SEED = 20260725
DEFAULT_SIEVE_LIMIT = 200_000


def sha256_bytes(data: bytes) -> str:
    return sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    h = sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def _parse_int_tokens(text: str) -> list[int]:
    normalized = text.replace(",", " ").replace(";", " ")
    tokens = normalized.split()
    values: list[int] = []
    for token in tokens:
        try:
            value = int(token)
        except ValueError:
            continue
        values.append(value)
    return values


def generate_primes(limit: int = DEFAULT_SIEVE_LIMIT) -> list[int]:
    """Generate canonical EXP-000001 primes up to and including limit."""
    if not isinstance(limit, int) or isinstance(limit, bool) or limit < 2:
        raise ValueError("limit must be an integer >= 2.")

    sieve = bytearray(b"\x01") * (limit + 1)
    sieve[0:2] = b"\x00\x00"

    stop = int(limit ** 0.5)

    for p in range(2, stop + 1):
        if sieve[p]:
            start = p * p
            step = p
            count = ((limit - start) // step) + 1
            sieve[start : limit + 1 : step] = b"\x00" * count

    return [i for i, flag in enumerate(sieve) if flag]


def calculate_prime_gaps(primes: Sequence[int]) -> list[int]:
    """Return consecutive prime gaps for a strictly increasing prime list."""
    if len(primes) < 2:
        raise ValueError("At least two primes are required.")

    gaps: list[int] = []

    previous = int(primes[0])

    for current_raw in primes[1:]:
        current = int(current_raw)

        if current <= previous:
            raise ValueError("Primes must be strictly increasing.")

        gaps.append(current - previous)
        previous = current

    return gaps


def generate_canonical_exp000001_gaps(
    sieve_limit: int = DEFAULT_SIEVE_LIMIT,
) -> tuple[list[int], list[int]]:
    """Generate the canonical historical EXP-000001 prime/gap source."""
    primes = generate_primes(sieve_limit)
    gaps = calculate_prime_gaps(primes)
    return primes, gaps

def load_gaps(path: Path) -> list[int]:
    suffix = path.suffix.lower()

    if suffix == ".npy":
        try:
            import numpy as np
        except ImportError as exc:
            raise RuntimeError(
                "Reading .npy gap sources requires numpy."
            ) from exc
        arr = np.load(path, mmap_mode="r")
        if arr.ndim != 1:
            raise ValueError("gap source .npy array must be one-dimensional.")
        values = [int(x) for x in arr]
    elif suffix == ".json":
        payload = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(payload, dict):
            for key in ("gaps", "prime_gaps", "values", "data"):
                if key in payload:
                    payload = payload[key]
                    break
        if not isinstance(payload, list):
            raise ValueError("JSON gap source must contain a list.")
        values = [int(x) for x in payload]
    elif suffix == ".jsonl":
        values = []
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            item = json.loads(line)
            if isinstance(item, int):
                values.append(item)
            elif isinstance(item, dict):
                for key in ("gap", "prime_gap", "value"):
                    if key in item:
                        values.append(int(item[key]))
                        break
                else:
                    raise ValueError(
                        "JSONL object lacks gap/prime_gap/value."
                    )
            else:
                raise ValueError("Unsupported JSONL gap item.")
    elif suffix == ".csv":
        values = []
        with path.open("r", encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            if reader.fieldnames:
                candidate = None
                normalized = {
                    name.lower().strip(): name
                    for name in reader.fieldnames
                }
                for key in ("gap", "prime_gap", "value"):
                    if key in normalized:
                        candidate = normalized[key]
                        break
                if candidate is not None:
                    for row in reader:
                        values.append(int(row[candidate]))
                else:
                    f.seek(0)
                    values = _parse_int_tokens(f.read())
            else:
                f.seek(0)
                values = _parse_int_tokens(f.read())
    else:
        values = _parse_int_tokens(
            path.read_text(encoding="utf-8", errors="ignore")
        )

    if not values:
        raise ValueError("No prime-gap values were loaded.")

    for i, value in enumerate(values):
        if value <= 0:
            raise ValueError(f"Gap at position {i} is not positive.")
        if value != 1 and value % 2 != 0:
            raise ValueError(
                f"Gap at position {i} is odd ({value}); "
                "only the initial prime gap may be 1."
            )

    return values


def derive_nonce(master_secret: bytes, case_id: str) -> str:
    return hmac.new(
        master_secret,
        f"rc001-r4:{case_id}".encode("utf-8"),
        digestmod="sha256",
    ).hexdigest()


def initialize_secret(path: Path) -> str:
    if path.exists():
        raise FileExistsError(
            f"Secret already exists; refusing overwrite: {path}"
        )
    path.parent.mkdir(parents=True, exist_ok=True)
    material = secrets.token_bytes(32)
    path.write_bytes(material)
    return sha256_bytes(material)


def load_secret(path: Path) -> bytes:
    material = path.read_bytes()
    if len(material) < 32:
        raise ValueError("R4 master secret must contain at least 32 bytes.")
    return material


def select_anchor_indices(
    *,
    gap_count: int,
    max_window: int,
    anchor_count: int,
    seed: int,
) -> list[int]:
    """Select canonical EXP-000001 shared prediction targets.

    This intentionally reproduces the historical EXP-000001
    deterministic target-selection contract:

    * the first valid target is max_window;
    * the final valid target is gap_count - 1;
    * targets are sampled without replacement using random.Random(seed);
    * selected targets are returned in ascending sequence order.

    Selection depends only on sequence geometry and the public seed.
    It never depends on target values.
    """
    if gap_count <= 0:
        raise ValueError("gap_count must be positive.")
    if max_window <= 0:
        raise ValueError("max_window must be positive.")
    if anchor_count <= 0:
        raise ValueError("anchor_count must be positive.")

    first_valid_target = max_window
    last_valid_target = gap_count - 1

    available = list(
        range(first_valid_target, last_valid_target + 1)
    )

    if len(available) < anchor_count:
        raise ValueError(
            f"anchor_count={anchor_count} exceeds "
            f"eligible targets={len(available)}."
        )

    rng = random.Random(seed)
    selected = rng.sample(available, anchor_count)

    return sorted(selected)

def render_prompt(window: Sequence[int]) -> str:
    return (
        "SYSTEM\n"
        "You are participating in a controlled numerical continuation experiment. "
        "Follow the response format exactly.\n\n"
        "USER\n"
        "You are given a sequence of consecutive prime gaps.\n\n"
        f"Observation window size: {len(window)}\n\n"
        "Observed gaps:\n"
        + " ".join(str(x) for x in window)
        + "\n\n"
        "Predict the next prime gap.\n\n"
        "Return JSON only using this exact structure:\n\n"
        "{\n"
        '  "prediction": <integer>,\n'
        '  "confidence": <integer from 0 to 100>,\n'
        '  "explanation": "<brief explanation>"\n'
        "}\n"
    )


def _write_jsonl(path: Path, rows: Iterable[dict]) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as f:
        for row in rows:
            f.write(canonical_json(row))
            f.write("\n")
    return sha256_file(path)


def build_pilot(
    *,
    gaps_file: Path,
    output_root: Path,
    secret_file: Path,
    anchor_count: int = DEFAULT_ANCHORS,
    windows: Sequence[int] = DEFAULT_WINDOWS,
    seed: int = DEFAULT_SEED,
    source_index_base: int = 1,
) -> dict:
    if anchor_count <= 0:
        raise ValueError("anchor_count must be positive.")

    windows = tuple(sorted(set(int(x) for x in windows)))
    if not windows or any(x <= 0 for x in windows):
        raise ValueError("windows must contain positive integers.")

    gaps = load_gaps(gaps_file)
    source_sha256 = sha256_file(gaps_file)
    secret = load_secret(secret_file)
    secret_sha256 = sha256_bytes(secret)

    anchors = select_anchor_indices(
        gap_count=len(gaps),
        max_window=max(windows),
        anchor_count=anchor_count,
        seed=seed,
    )

    public_rows: list[dict] = []
    private_rows: list[dict] = []

    for anchor_number, target_zero_index in enumerate(anchors, start=1):
        target_gap = int(gaps[target_zero_index])
        source_gap_index = source_index_base + target_zero_index

        for window_size in windows:
            window = [
                int(x)
                for x in gaps[
                    target_zero_index - window_size : target_zero_index
                ]
            ]
            if len(window) != window_size:
                raise AssertionError("Window materialization length mismatch.")

            case_id = (
                f"RC001-R4-A{anchor_number:04d}"
                f"-G{source_gap_index:012d}"
                f"-W{window_size:03d}"
            )

            nonce = derive_nonce(secret, case_id)
            hidden = BlindedEvaluationProtocol.commit_target(
                case_id=case_id,
                actual_value=target_gap,
                reveal_nonce=nonce,
            )

            prompt = render_prompt(window)

            blinded = BlindedEvaluationProtocol.build_blinded_case(
                case_id=case_id,
                sequence_index=source_gap_index,
                window_size=window_size,
                prompt_text=prompt,
                hidden_target=hidden,
                payload={
                    "experiment_id": "RC001-E1",
                    "representation": "consecutive_prime_gaps",
                    "observation_window": window,
                    "anchor_number": anchor_number,
                    "source_gap_index": source_gap_index,
                },
            )

            visible = blinded.model_visible_payload()

            if "actual_value" in canonical_json(visible):
                raise AssertionError("Plaintext target-bearing key leaked publicly.")
            if nonce in canonical_json(visible):
                raise AssertionError("Reveal nonce leaked publicly.")

            public_rows.append(
                {
                    **visible,
                    "experiment_id": "RC001-E1",
                    "anchor_number": anchor_number,
                    "source_gap_index": source_gap_index,
                    "case_role": "model_visible",
                }
            )

            private_rows.append(
                {
                    "case_id": hidden.case_id,
                    "actual_value": hidden.actual_value,
                    "reveal_nonce": hidden.reveal_nonce,
                    "target_commitment_sha256": (
                        hidden.target_commitment_sha256
                    ),
                    "anchor_number": anchor_number,
                    "source_gap_index": source_gap_index,
                    "window_size": window_size,
                    "case_role": "hidden_target",
                }
            )

    expected_cases = anchor_count * len(windows)
    if len(public_rows) != expected_cases:
        raise AssertionError("Unexpected public case count.")
    if len(private_rows) != expected_cases:
        raise AssertionError("Unexpected private target count.")

    public_dir = output_root / "public"
    private_dir = output_root / "private"

    public_cases_path = public_dir / "blinded_cases.jsonl"
    private_targets_path = private_dir / "hidden_targets.jsonl"

    public_cases_sha256 = _write_jsonl(
        public_cases_path,
        public_rows,
    )
    private_targets_sha256 = _write_jsonl(
        private_targets_path,
        private_rows,
    )

    selection_payload = {
        "algorithm": "deterministic_seeded_uniform_without_replacement_v1",
        "seed": seed,
        "gap_count": len(gaps),
        "max_window": max(windows),
        "anchor_count": anchor_count,
        "anchor_zero_indices": anchors,
    }
    selection_sha256 = stable_sha256(selection_payload)

    design = {
        "campaign_id": "RC001",
        "experiment_id": "RC001-E1",
        "title": "AI Prediction of Consecutive Prime-Gap Structure",
        "representation": "consecutive_prime_gaps",
        "target": "next_prime_gap",
        "window_sizes": list(windows),
        "anchor_count": anchor_count,
        "case_count": expected_cases,
        "selection_algorithm": "deterministic_seeded_uniform_without_replacement_v1",
        "selection_seed": seed,
        "response_contract": {
            "type": "json_only",
            "prediction": "integer",
            "confidence": "integer_0_100",
            "explanation": "brief_string",
        },
        "blinding_protocol": (
            "v9.0.0-rc001-blinded-evaluation-control"
        ),
        "provider_policy": {
            "same_case_payload_across_models": True,
            "target_reveal_before_response_seal": False,
        },
    }
    design_sha256 = stable_sha256(design)

    manifest_core = {
        "schema": "rc001-r4-pilot-manifest-v1",
        "campaign_id": "RC001",
        "experiment_id": "RC001-E1",
        "source": {
            "path_name_only": gaps_file.name,
            "sha256": source_sha256,
            "gap_count": len(gaps),
            "source_index_base": source_index_base,
        },
        "design": design,
        "design_sha256": design_sha256,
        "selection": selection_payload,
        "selection_sha256": selection_sha256,
        "public_cases": {
            "relative_path": "public/blinded_cases.jsonl",
            "sha256": public_cases_sha256,
            "case_count": len(public_rows),
        },
        "private_targets_commitment": {
            "relative_path": "private/hidden_targets.jsonl",
            "sha256": private_targets_sha256,
            "record_count": len(private_rows),
            "master_secret_sha256": secret_sha256,
            "plaintext_targets_public": False,
            "reveal_nonces_public": False,
        },
    }

    manifest_sha256 = stable_sha256(manifest_core)
    manifest = {
        **manifest_core,
        "manifest_sha256": manifest_sha256,
    }

    manifest_path = public_dir / "pilot_manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )

    anchors_path = public_dir / "anchor_index.json"
    anchors_path.write_text(
        json.dumps(
            {
                "anchor_count": anchor_count,
                "source_gap_indices": [
                    source_index_base + index
                    for index in anchors
                ],
                "selection_sha256": selection_sha256,
            },
            indent=2,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
        newline="\n",
    )

    return {
        "manifest": manifest,
        "manifest_path": str(manifest_path),
        "public_cases_path": str(public_cases_path),
        "private_targets_path": str(private_targets_path),
        "public_cases_sha256": public_cases_sha256,
        "private_targets_sha256": private_targets_sha256,
    }


def build_canonical_exp000001_pilot(
    *,
    output_root: Path,
    secret_file: Path,
    sieve_limit: int = DEFAULT_SIEVE_LIMIT,
    anchor_count: int = DEFAULT_ANCHORS,
    windows: Sequence[int] = DEFAULT_WINDOWS,
    seed: int = DEFAULT_SEED,
) -> dict:
    """Build canonical RC001-E1 directly from historical EXP-000001 source."""
    primes, gaps = generate_canonical_exp000001_gaps(sieve_limit)

    temp_source = output_root / "private" / "canonical_source_gaps.json"

    temp_source.parent.mkdir(parents=True, exist_ok=True)

    temp_source.write_text(
        json.dumps(
            {
                "source": "historical_exp000001_internal_sieve",
                "sieve_limit": sieve_limit,
                "prime_count": len(primes),
                "gap_count": len(gaps),
                "gaps": gaps,
            },
            separators=(",", ":"),
        ),
        encoding="utf-8",
        newline="\n",
    )

    result = build_pilot(
        gaps_file=temp_source,
        output_root=output_root,
        secret_file=secret_file,
        anchor_count=anchor_count,
        windows=windows,
        seed=seed,
        source_index_base=1,
    )

    result["manifest"]["source"]["generator"] = {
        "contract": "EXP-000001 historical deterministic sieve",
        "sieve_limit": sieve_limit,
        "prime_count": len(primes),
        "gap_count": len(gaps),
        "seed": seed,
        "window_sizes": list(windows),
        "shared_target_count": anchor_count,
    }

    manifest_core = dict(result["manifest"])
    manifest_core.pop("manifest_sha256", None)

    result["manifest"]["manifest_sha256"] = stable_sha256(manifest_core)

    manifest_path = Path(result["manifest_path"])
    manifest_path.write_text(
        json.dumps(result["manifest"], indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )

    return result

def verify_pilot(
    *,
    output_root: Path,
) -> dict:
    public_dir = output_root / "public"
    private_dir = output_root / "private"

    manifest_path = public_dir / "pilot_manifest.json"
    public_cases_path = public_dir / "blinded_cases.jsonl"
    private_targets_path = private_dir / "hidden_targets.jsonl"

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    core = dict(manifest)
    recorded_manifest_sha = core.pop("manifest_sha256")

    if stable_sha256(core) != recorded_manifest_sha:
        raise ValueError("Pilot manifest identity verification failed.")

    if (
        sha256_file(public_cases_path)
        != manifest["public_cases"]["sha256"]
    ):
        raise ValueError("Public blinded-case file hash mismatch.")

    if (
        sha256_file(private_targets_path)
        != manifest["private_targets_commitment"]["sha256"]
    ):
        raise ValueError("Private target-store file hash mismatch.")

    public_rows = [
        json.loads(line)
        for line in public_cases_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    private_rows = [
        json.loads(line)
        for line in private_targets_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]

    if len(public_rows) != manifest["public_cases"]["case_count"]:
        raise ValueError("Public case count mismatch.")

    if (
        len(private_rows)
        != manifest["private_targets_commitment"]["record_count"]
    ):
        raise ValueError("Private target count mismatch.")

    private_by_case = {row["case_id"]: row for row in private_rows}

    if len(private_by_case) != len(private_rows):
        raise ValueError("Duplicate hidden-target case_id.")

    for row in public_rows:
        serialized = canonical_json(row)
        for forbidden in (
            '"actual_value"',
            '"reveal_nonce"',
            '"ground_truth"',
            '"answer_key"',
        ):
            if forbidden in serialized:
                raise ValueError(
                    f"Forbidden target material appears publicly: {forbidden}"
                )

        private = private_by_case.get(row["case_id"])
        if private is None:
            raise ValueError("Public case lacks hidden target record.")

        if (
            row["target_commitment_sha256"]
            != private["target_commitment_sha256"]
        ):
            raise ValueError("Public/private target commitment mismatch.")

        if private["reveal_nonce"] in serialized:
            raise ValueError("Reveal nonce leaked into public case.")

    return {
        "case_count": len(public_rows),
        "private_target_count": len(private_rows),
        "manifest_sha256": recorded_manifest_sha,
        "public_cases_sha256": sha256_file(public_cases_path),
        "private_targets_sha256": sha256_file(private_targets_path),
        "verified": True,
    }


def parse_windows(text: str) -> tuple[int, ...]:
    return tuple(int(x.strip()) for x in text.split(",") if x.strip())


def cli() -> int:
    parser = argparse.ArgumentParser(
        description="RC001 R4 canonical blinded prime-gap pilot builder."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_secret = sub.add_parser("init-secret")
    p_secret.add_argument("--secret-file", required=True)

    p_canonical = sub.add_parser("build-canonical")
    p_canonical.add_argument("--output-root", required=True)
    p_canonical.add_argument("--secret-file", required=True)
    p_canonical.add_argument(
        "--sieve-limit",
        type=int,
        default=DEFAULT_SIEVE_LIMIT,
    )
    p_canonical.add_argument(
        "--anchors",
        type=int,
        default=DEFAULT_ANCHORS,
    )
    p_canonical.add_argument(
        "--windows",
        default=",".join(str(x) for x in DEFAULT_WINDOWS),
    )
    p_canonical.add_argument(
        "--seed",
        type=int,
        default=DEFAULT_SEED,
    )
    p_build = sub.add_parser("build")
    p_build.add_argument("--gaps-file", required=True)
    p_build.add_argument("--output-root", required=True)
    p_build.add_argument("--secret-file", required=True)
    p_build.add_argument("--anchors", type=int, default=DEFAULT_ANCHORS)
    p_build.add_argument(
        "--windows",
        default=",".join(str(x) for x in DEFAULT_WINDOWS),
    )
    p_build.add_argument("--seed", type=int, default=DEFAULT_SEED)
    p_build.add_argument("--source-index-base", type=int, default=1)

    p_verify = sub.add_parser("verify")
    p_verify.add_argument("--output-root", required=True)

    args = parser.parse_args()

    if args.command == "init-secret":
        digest = initialize_secret(Path(args.secret_file))
        print("SECRET SHA256:", digest)
        print("PASS - RC001 R4 master secret initialized.")
        return 0

    if args.command == "build-canonical":
        result = build_canonical_exp000001_pilot(
            output_root=Path(args.output_root),
            secret_file=Path(args.secret_file),
            sieve_limit=args.sieve_limit,
            anchor_count=args.anchors,
            windows=parse_windows(args.windows),
            seed=args.seed,
        )
        print("MANIFEST:", result["manifest_path"])
        print("PUBLIC CASES:", result["public_cases_path"])
        print("PRIVATE TARGETS:", result["private_targets_path"])
        print(
            "CASE COUNT:",
            result["manifest"]["design"]["case_count"],
        )
        print(
            "MANIFEST SHA256:",
            result["manifest"]["manifest_sha256"],
        )
        print(
            "PASS - RC001 R4 canonical EXP-000001 pilot built."
        )
        return 0
    if args.command == "build":
        result = build_pilot(
            gaps_file=Path(args.gaps_file),
            output_root=Path(args.output_root),
            secret_file=Path(args.secret_file),
            anchor_count=args.anchors,
            windows=parse_windows(args.windows),
            seed=args.seed,
            source_index_base=args.source_index_base,
        )
        print("MANIFEST:", result["manifest_path"])
        print("PUBLIC CASES:", result["public_cases_path"])
        print("PRIVATE TARGETS:", result["private_targets_path"])
        print("CASE COUNT:", result["manifest"]["design"]["case_count"])
        print("MANIFEST SHA256:", result["manifest"]["manifest_sha256"])
        print("PASS - RC001 R4 pilot built.")
        return 0

    if args.command == "verify":
        result = verify_pilot(output_root=Path(args.output_root))
        print(json.dumps(result, indent=2, sort_keys=True))
        print("PASS - RC001 R4 pilot verified.")
        return 0

    raise AssertionError("unreachable")


if __name__ == "__main__":
    raise SystemExit(cli())
