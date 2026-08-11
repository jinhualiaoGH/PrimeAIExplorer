from __future__ import annotations

from copy import deepcopy
import json
from pathlib import Path

from .r9_release_manifest import (
    sha256_file,
    stable_sha256,
)


def verify_release_bundle(
    release_root: str | Path,
) -> dict:

    root = Path(release_root)

    manifest_path = root / "manifest.json"

    if not manifest_path.is_file():
        raise ValueError(
            "Release manifest is missing."
        )

    manifest = json.loads(
        manifest_path.read_text(
            encoding="utf-8"
        )
    )

    stored_release_fingerprint = (
        manifest.get(
            "release_fingerprint_sha256"
        )
    )

    fingerprint_source = deepcopy(manifest)

    fingerprint_source.pop(
        "release_fingerprint_sha256",
        None,
    )

    computed_release_fingerprint = (
        stable_sha256(
            fingerprint_source
        )
    )

    if (
        stored_release_fingerprint
        != computed_release_fingerprint
    ):
        raise ValueError(
            "Release manifest fingerprint mismatch."
        )

    verified = 0

    root_resolved = root.resolve()

    for artifact in manifest.get(
        "artifacts",
        [],
    ):

        relative = Path(
            artifact["path"]
        )

        if (
            relative.is_absolute()
            or ".." in relative.parts
        ):
            raise ValueError(
                "Unsafe artifact path in manifest."
            )

        path = (
            root / relative
        ).resolve()

        if (
            path != root_resolved
            and root_resolved not in path.parents
        ):
            raise ValueError(
                "Artifact escapes release root."
            )

        if not path.is_file():
            raise ValueError(
                f"Release artifact missing: "
                f"{artifact['path']}"
            )

        if (
            path.stat().st_size
            != int(artifact["bytes"])
        ):
            raise ValueError(
                f"Artifact size mismatch: "
                f"{artifact['path']}"
            )

        if (
            sha256_file(path)
            != artifact["sha256"]
        ):
            raise ValueError(
                f"Artifact SHA-256 mismatch: "
                f"{artifact['path']}"
            )

        verified += 1

    return {
        "passed": True,
        "artifacts_verified": verified,
        "release_fingerprint_sha256":
            computed_release_fingerprint,
        "scientific_fingerprint_sha256":
            manifest[
                "scientific_fingerprint_sha256"
            ],
        "source_commit":
            manifest["source"]["commit"],
        "source_tag":
            manifest["source"]["tag"],
    }


def verify_source_provenance(
    manifest: dict,
    *,
    expected_commit: str,
    expected_tag: str,
) -> dict:

    actual_commit = (
        manifest.get("source", {})
        .get("commit")
    )

    actual_tag = (
        manifest.get("source", {})
        .get("tag")
    )

    passed = (
        actual_commit == expected_commit
        and actual_tag == expected_tag
    )

    return {
        "passed": passed,
        "expected_commit": expected_commit,
        "actual_commit": actual_commit,
        "expected_tag": expected_tag,
        "actual_tag": actual_tag,
    }


def verify_reveal_pair(
    *,
    pre_reveal_publication: dict,
    post_reveal_publication: dict,
) -> dict:

    if (
        pre_reveal_publication.get(
            "reveal_state"
        )
        != "sealed"
    ):
        raise ValueError(
            "Pre-reveal publication is not sealed."
        )

    if (
        post_reveal_publication.get(
            "reveal_state"
        )
        != "revealed"
    ):
        raise ValueError(
            "Post-reveal publication is not revealed."
        )

    before = pre_reveal_publication.get(
        "scientific_fingerprint_sha256"
    )

    after = post_reveal_publication.get(
        "scientific_fingerprint_sha256"
    )

    if not before or before != after:
        raise ValueError(
            "Scientific fingerprint differs "
            "across reveal boundary."
        )

    return {
        "passed": True,
        "scientific_fingerprint_sha256":
            before,
    }
