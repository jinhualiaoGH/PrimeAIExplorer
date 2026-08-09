import hashlib, json
from typing import Any
from .contracts import ScientificCampaignDefinition

def canonical_json_bytes(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")

def sha256_json(value: Any) -> str:
    return hashlib.sha256(canonical_json_bytes(value)).hexdigest()

def campaign_sha256(campaign: ScientificCampaignDefinition) -> str:
    return sha256_json(campaign.identity_payload())

def campaign_run_namespace(campaign: ScientificCampaignDefinition) -> str:
    return "K1-" + campaign_sha256(campaign)[:20].upper()
