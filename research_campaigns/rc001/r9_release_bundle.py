from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import shutil
from typing import Iterable

from .r9_release_manifest import (
    ArtifactRecord,
    build_release_manifest,
    sha256_file,
    write_release_manifest,
)


@dataclass(frozen=True)
class BundleArtifact:
    logical_path: str
    source_path: str | Path
    role: str


def _safe_target(
    root: Path,
    logical_path: str,
) -> Path:

    normalized = logical_path.replace(
        "\\",
        "/",
    )

    relative = Path(normalized)

    if relative.is_absolute():
        raise ValueError(
            f"Absolute bundle path prohibited: "
            f"{logical_path}"
        )

    if ".." in relative.parts:
        raise ValueError(
            f"Bundle path traversal prohibited: "
            f"{logical_path}"
        )

    root_resolved = root.resolve()

    target = (
        root / relative
    ).resolve()

    if (
        target != root_resolved
        and root_resolved not in target.parents
    ):
        raise ValueError(
            f"Bundle target escapes release root: "
            f"{logical_path}"
        )

    return target


def _copy_verified(
    *,
    source: Path,
    target: Path,
) -> None:

    if not source.is_file():
        raise ValueError(
            f"Release source does not exist: {source}"
        )

    target.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    source_hash = sha256_file(source)

    if target.exists():

        if sha256_file(target) != source_hash:
            raise ValueError(
                "Existing release artifact differs: "
                f"{target}"
            )

        return

    shutil.copyfile(
        source,
        target,
    )

    if sha256_file(target) != source_hash:
        raise RuntimeError(
            f"Artifact verification failed: {target}"
        )


def _build_report(
    *,
    campaign_id: str,
    scientific_fingerprint_sha256: str,
    source_commit: str,
    source_tag: str,
    artifacts: list[BundleArtifact],
) -> str:

    lines = [
        "# RC001 Reproducible Scientific Campaign Release",
        "",
        f"Campaign: {campaign_id}",
        "",
        (
            "Scientific fingerprint: "
            f"`{scientific_fingerprint_sha256}`"
        ),
        "",
        f"Source commit: `{source_commit}`",
        "",
        f"Source tag: `{source_tag}`",
        "",
        "## Release artifacts",
        "",
    ]

    for artifact in sorted(
        artifacts,
        key=lambda item: item.logical_path,
    ):
        lines.append(
            f"- `{artifact.logical_path}` "
            f"— {artifact.role}"
        )

    lines.extend(
        [
            "",
            "## Reproducibility contract",
            "",
            (
                "All release artifacts are fingerprinted "
                "by SHA-256 in `manifest.json`."
            ),
            "",
        ]
    )

    return "\n".join(lines)


def materialize_release_bundle(
    *,
    output_root: str | Path,
    campaign_id: str,
    scientific_fingerprint_sha256: str,
    source_commit: str,
    source_tag: str,
    artifacts: Iterable[BundleArtifact],
) -> dict:

    root = Path(output_root)

    root.mkdir(
        parents=True,
        exist_ok=True,
    )

    items = list(artifacts)

    logical_paths = [
        item.logical_path
        for item in items
    ]

    if (
        len(logical_paths)
        != len(set(logical_paths))
    ):
        raise ValueError(
            "Duplicate logical path in release bundle."
        )

    for item in items:

        target = _safe_target(
            root,
            item.logical_path,
        )

        _copy_verified(
            source=Path(item.source_path),
            target=target,
        )

    report_path = root / "REPORT.md"

    report = _build_report(
        campaign_id=campaign_id,
        scientific_fingerprint_sha256=(
            scientific_fingerprint_sha256
        ),
        source_commit=source_commit,
        source_tag=source_tag,
        artifacts=items,
    )

    report_payload = report + "\n"

    if report_path.exists():

        if report_path.read_text(
            encoding="utf-8"
        ) != report_payload:
            raise ValueError(
                "Existing REPORT.md differs."
            )

    else:
        report_path.write_text(
            report_payload,
            encoding="utf-8",
        )

    records = []

    for item in items:

        target = _safe_target(
            root,
            item.logical_path,
        )

        records.append(
            ArtifactRecord(
                path=item.logical_path.replace(
                    "\\",
                    "/",
                ),
                role=item.role,
                sha256=sha256_file(target),
                bytes=target.stat().st_size,
            )
        )

    records.append(
        ArtifactRecord(
            path="REPORT.md",
            role="human_readable_release_report",
            sha256=sha256_file(report_path),
            bytes=report_path.stat().st_size,
        )
    )

    manifest = build_release_manifest(
        campaign_id=campaign_id,
        scientific_fingerprint_sha256=(
            scientific_fingerprint_sha256
        ),
        source_commit=source_commit,
        source_tag=source_tag,
        artifacts=records,
    )

    write_release_manifest(
        root / "manifest.json",
        manifest,
    )

    return manifest
