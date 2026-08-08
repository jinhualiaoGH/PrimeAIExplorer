from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from kernel.exceptions import ValidationError

from .observatory import ComparativeScienceObservatorySnapshot


def snapshot_json_bytes(
    snapshot: ComparativeScienceObservatorySnapshot,
) -> bytes:
    if not isinstance(
        snapshot,
        ComparativeScienceObservatorySnapshot,
    ):
        raise ValidationError(
            "snapshot must be ComparativeScienceObservatorySnapshot."
        )

    return (
        json.dumps(
            snapshot.to_dict(),
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
        )
        + "\n"
    ).encode("utf-8")


def export_snapshot_json(
    snapshot: ComparativeScienceObservatorySnapshot,
    path: str | Path,
) -> Path:
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(
        snapshot_json_bytes(snapshot)
    )
    return destination
