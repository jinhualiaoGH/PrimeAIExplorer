from __future__ import annotations

from hashlib import sha256
from typing import Iterable
import json


NUMERIC_FIELDS = {
    "rank",
    "mean_score",
    "evaluations",
    "passed",
    "failed",
}


def canonical_json(value: object) -> str:
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )


def stable_sha256(value: object) -> str:
    return sha256(
        canonical_json(value).encode("utf-8")
    ).hexdigest()


def build_pre_reveal_artifact(
    *,
    ranking: Iterable[dict],
    pairwise: Iterable[dict],
    uncertainty: Iterable[dict],
) -> dict:

    artifact = {
        "schema_version": "rc001-r7",
        "ranking": list(ranking),
        "pairwise": list(pairwise),
        "uncertainty": list(uncertainty),
    }

    artifact["analysis_sha256"] = (
        stable_sha256(artifact)
    )

    return artifact


def attach_identity_to_ranking(
    ranking: Iterable[dict],
    reveal_manifest: dict,
) -> list[dict]:

    mappings = {
        row["blind_id"]: row
        for row in reveal_manifest["mappings"]
    }

    output = []

    for row in ranking:

        blind_id = row["blind_id"]

        if blind_id not in mappings:
            raise ValueError(
                "Missing reveal identity for "
                f"blind_id: {blind_id}"
            )

        identity = mappings[blind_id]

        revealed = dict(row)
        revealed["provider"] = identity["provider"]
        revealed["model"] = identity["model"]

        output.append(revealed)

    return output


def numeric_projection(
    ranking: Iterable[dict],
) -> list[dict]:

    output = []

    for row in ranking:

        projected = {
            key: row[key]
            for key in sorted(NUMERIC_FIELDS)
            if key in row
        }

        projected["blind_id"] = row["blind_id"]

        output.append(projected)

    return output


def verify_reveal_invariance(
    *,
    pre_reveal_ranking: Iterable[dict],
    post_reveal_ranking: Iterable[dict],
) -> dict:

    before = numeric_projection(
        pre_reveal_ranking
    )

    after = numeric_projection(
        post_reveal_ranking
    )

    if before != after:
        raise ValueError(
            "Reveal altered pre-reveal numerical results."
        )

    return {
        "invariant": True,
        "pre_reveal_sha256": stable_sha256(
            before
        ),
        "post_reveal_sha256": stable_sha256(
            after
        ),
    }
