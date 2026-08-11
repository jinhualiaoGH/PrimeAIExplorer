from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import json
from typing import Any, Iterable


IDENTITY_KEYS = {
    "provider",
    "provider_name",
    "model",
    "model_name",
}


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


def _assert_identity_free(value: Any) -> None:
    if isinstance(value, dict):
        for key, child in value.items():
            if str(key).strip().lower() in IDENTITY_KEYS:
                raise ValueError(
                    f"pre-reveal identity field prohibited: {key}"
                )
            _assert_identity_free(child)

    elif isinstance(value, list):
        for child in value:
            _assert_identity_free(child)


def build_pre_reveal_publication(
    *,
    campaign_id: str,
    ranking: Iterable[dict],
    pairwise: Iterable[dict],
    uncertainty: Iterable[dict],
) -> dict:
    publication = {
        "schema": "primeaiexplorer.rc001.r8.publication.v1",
        "campaign_id": str(campaign_id),
        "reveal_state": "sealed",
        "ranking": deepcopy(list(ranking)),
        "pairwise": deepcopy(list(pairwise)),
        "uncertainty": deepcopy(list(uncertainty)),
    }

    _assert_identity_free(publication)

    publication["scientific_fingerprint_sha256"] = (
        stable_sha256(
            {
                "ranking": publication["ranking"],
                "pairwise": publication["pairwise"],
                "uncertainty": publication["uncertainty"],
            }
        )
    )

    return publication


def build_post_reveal_publication(
    *,
    pre_reveal_publication: dict,
    revealed_ranking: Iterable[dict],
    reveal_manifest: dict,
    reveal_audit: dict,
) -> dict:
    if pre_reveal_publication.get("reveal_state") != "sealed":
        raise ValueError(
            "source publication must be pre-reveal/sealed"
        )

    publication = deepcopy(pre_reveal_publication)

    publication["reveal_state"] = "revealed"
    publication["ranking"] = deepcopy(list(revealed_ranking))
    publication["reveal_manifest"] = deepcopy(reveal_manifest)
    publication["reveal_audit"] = deepcopy(reveal_audit)

    return publication


def verify_scientific_invariance(
    *,
    pre_reveal_publication: dict,
    post_reveal_publication: dict,
) -> dict:
    before = pre_reveal_publication.get(
        "scientific_fingerprint_sha256"
    )
    after = post_reveal_publication.get(
        "scientific_fingerprint_sha256"
    )

    passed = bool(before) and before == after

    return {
        "passed": passed,
        "pre_reveal_sha256": before,
        "post_reveal_sha256": after,
    }
