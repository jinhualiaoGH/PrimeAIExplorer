from dataclasses import dataclass
from typing import Any
from kernel.exceptions import ValidationError
from .contracts import ScientificCampaignDefinition
from .identity import campaign_sha256, sha256_json

@dataclass(frozen=True, slots=True)
class CampaignRunCell:
    run_id: str
    campaign_sha256: str
    input_id: str
    target_id: str
    ordinal: int
    def to_dict(self):
        return {"run_id": self.run_id, "campaign_sha256": self.campaign_sha256, "input_id": self.input_id, "target_id": self.target_id, "ordinal": self.ordinal}

@dataclass(frozen=True, slots=True)
class CampaignPlan:
    campaign_id: str
    campaign_sha256: str
    cells: tuple[CampaignRunCell, ...]
    def identity_payload(self):
        return {"schema_version": "k1.0", "campaign_id": self.campaign_id, "campaign_sha256": self.campaign_sha256, "cells": [x.to_dict() for x in self.cells]}
    @property
    def plan_sha256(self): return sha256_json(self.identity_payload())
    def to_dict(self):
        payload = self.identity_payload()
        payload["plan_sha256"] = self.plan_sha256
        return payload

class ScientificCampaignPlanner:
    def build_plan(self, campaign: ScientificCampaignDefinition) -> CampaignPlan:
        if not isinstance(campaign, ScientificCampaignDefinition):
            raise ValidationError("campaign must be ScientificCampaignDefinition.")
        digest = campaign_sha256(campaign)
        cells = []
        ordinal = 0
        for input_binding in campaign.inputs:
            for target_binding in campaign.targets:
                ordinal += 1
                seed = {"campaign_sha256": digest, "input_id": input_binding.input_id, "target_id": target_binding.target_id, "ordinal": ordinal}
                cells.append(CampaignRunCell(
                    run_id="RUN-" + sha256_json(seed)[:20].upper(),
                    campaign_sha256=digest,
                    input_id=input_binding.input_id,
                    target_id=target_binding.target_id,
                    ordinal=ordinal,
                ))
        if len(cells) > campaign.budget.max_runs:
            raise ValidationError("campaign plan exceeds execution budget max_runs.")
        return CampaignPlan(campaign.campaign_id, digest, tuple(cells))
