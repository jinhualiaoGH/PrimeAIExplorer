from dataclasses import dataclass
from typing import Any
from kernel.exceptions import ValidationError
from .contracts import ScientificCampaignDefinition

@dataclass(frozen=True, slots=True)
class PhaseBridgeContract:
    source_phase: str
    target_phase: str
    purpose: str
    def to_dict(self): return {"source_phase": self.source_phase, "target_phase": self.target_phase, "purpose": self.purpose}

PHASE_K1_BRIDGES = (
    PhaseBridgeContract("H", "K", "campaign execution and result materialization"),
    PhaseBridgeContract("I", "K", "durable persistence, checkpoints, releases, and catalogs"),
    PhaseBridgeContract("J", "K", "comparative scientific analysis and observatory publication"),
)

def validate_phase_k1_bridge(campaign: ScientificCampaignDefinition):
    if not isinstance(campaign, ScientificCampaignDefinition):
        raise ValidationError("campaign must be ScientificCampaignDefinition.")
    return PHASE_K1_BRIDGES
