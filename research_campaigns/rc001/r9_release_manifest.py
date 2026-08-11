from __future__ import annotations

from dataclasses import asdict, dataclass
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import re
from typing import Any, Iterable


_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


@dataclass(frozen=True)
class ArtifactRecord:
    path: str
    role: str
    sha256: str
    bytes: int


def canonical_json(value: Any) -> str:
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )


def stable_sha256(value: Any) -> str:
    return sha256(
        canonical_json(value).encode("utf-8")
    ).hexdigest()


def sha256_file(path: str | Path) -> str:
    source = Path(path)

    digest = sha256()

    with source.open("rb") as handle:
        for chunk in iter(
            lambda: handle.read(1024 * 1024),
            b"",
        ):
            digest.update(chunk)

    return digest.hexdigest()


def _validate_relative_path(path: str) -> None:
    parsed = PurePosixPath(path)

    if not path.strip():
        raise ValueError(
            "Artifact path may not be empty."
        )

    if parsed.is_absolute():
        raise ValueError(
            f"Artifact path must be relative: {path}"
        )

    if ".." in parsed.parts:
        raise ValueError(
            f"Artifact path traversal prohibited: {path}"
        )


def build_release_manifest(
    *,
    campaign_id: str,
    scientific_fingerprint_sha256: str,
    source_commit: str,
    source_tag: str,
    artifacts: Iterable[ArtifactRecord],
) -> dict:

    fingerprint = (
        str(scientific_fingerprint_sha256)
        .strip()
        .lower()
    )

    if not _SHA256_RE.fullmatch(fingerprint):
        raise ValueError(
            "scientific_fingerprint_sha256 "
            "must be a 64-character hexadecimal SHA-256."
        )

    rows = list(artifacts)

    paths = []

    for row in rows:
        _validate_relative_path(row.path)
        paths.append(row.path)

    if len(paths) != len(set(paths)):
        raise ValueError(
            "Duplicate artifact path in release manifest."
        )

    ordered = sorted(
        rows,
        key=lambda row: row.path,
    )

    manifest = {
        "schema":
            "primeaiexplorer.rc001.r9.release-manifest.v1",
        "campaign_id": str(campaign_id),
        "scientific_fingerprint_sha256":
            fingerprint,
        "source": {
            "commit": str(source_commit),
            "tag": str(source_tag),
        },
        "artifacts": [
            asdict(row)
            for row in ordered
        ],
    }

    manifest["release_fingerprint_sha256"] = (
        stable_sha256(manifest)
    )

    return manifest


def write_release_manifest(
    path: str | Path,
    manifest: dict,
) -> None:

    target = Path(path)

    payload = (
        json.dumps(
            manifest,
            sort_keys=True,
            indent=2,
            ensure_ascii=False,
        )
        + "\n"
    )

    if target.exists():

        existing = target.read_text(
            encoding="utf-8"
        )

        if existing != payload:
            raise ValueError(
                "Existing release manifest differs; "
                "refusing destructive rewrite."
            )

        return

    target.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    target.write_text(
        payload,
        encoding="utf-8",
    )
