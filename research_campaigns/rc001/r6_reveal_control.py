from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from typing import Iterable
import json


@dataclass(frozen=True)
class RevealAuthorization:
    campaign_id: str
    authorized_by: str
    reason: str


@dataclass(frozen=True)
class RevealRecord:
    blind_id: str
    provider: str
    model: str
    sealed_sha256: str


def _canonical_sha256(value: object) -> str:
    payload = json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")

    return sha256(payload).hexdigest()


def build_reveal_manifest(
    *,
    authorization: RevealAuthorization,
    mappings: Iterable[RevealRecord],
) -> dict:

    if not authorization.authorized_by.strip():
        raise ValueError(
            "Reveal authorization requires authorized_by."
        )

    rows = list(mappings)

    blind_ids = [
        row.blind_id
        for row in rows
    ]

    if len(blind_ids) != len(set(blind_ids)):
        raise ValueError(
            "Duplicate blind_id in reveal mapping."
        )

    ordered = sorted(
        (
            {
                "blind_id": row.blind_id,
                "provider": row.provider,
                "model": row.model,
                "sealed_sha256": row.sealed_sha256,
            }
            for row in rows
        ),
        key=lambda row: row["blind_id"],
    )

    manifest = {
        "schema_version": "rc001-r6",
        "campaign_id": authorization.campaign_id,
        "authorized_by": authorization.authorized_by,
        "reason": authorization.reason,
        "mappings": ordered,
    }

    manifest["manifest_sha256"] = (
        _canonical_sha256(manifest)
    )

    return manifest


def write_reveal_manifest(
    path: str | Path,
    manifest: dict,
) -> None:

    target = Path(path)

    if target.exists():
        existing = json.loads(
            target.read_text(encoding="utf-8")
        )

        if existing != manifest:
            raise ValueError(
                "Existing reveal manifest differs; "
                "refusing destructive rewrite."
            )

        return

    target.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    target.write_text(
        json.dumps(
            manifest,
            indent=2,
            sort_keys=True,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )
