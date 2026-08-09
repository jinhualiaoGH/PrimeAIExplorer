from __future__ import annotations

from kernel.exceptions import ValidationError

from .integration_contracts import PhaseKArchitectureManifest


PHASE_K_REQUIRED_TAGS = (
    "v6.0.0-phase-k1",
    "v6.0.0-phase-k2",
    "v6.0.0-phase-k3",
    "v6.0.0-phase-k4",
    "v6.0.0-phase-k5",
    "v6.0.0-phase-k6",
    "v6.0.0-phase-k7",
    "v6.0.0-phase-k8",
)

PHASE_K_REQUIRED_PUBLIC_SYMBOLS = (
    "ScientificCampaignDefinition",
    "ScientificCampaignPlanner",
    "CampaignMaterializer",
    "AutomatedExecutionCoordinator",
    "CampaignStateSnapshot",
    "CampaignObservationAdapter",
    "AutomatedComparativeAnalysisPipeline",
    "ScientificCampaignResultSynthesizer",
    "ScientificCampaignResult",
    "ScientificPublicationBundle",
    "build_publication_bundle",
    "PhaseKIntegrationRunner",
    "PhaseKIntegrationResult",
    "PhaseKArchitectureManifest",
)


def build_phase_k_architecture_manifest(
    *,
    architecture_id: str = "PrimeAIExplorer-Phase-K",
    architecture_version: str = "6.0.0",
) -> PhaseKArchitectureManifest:
    return PhaseKArchitectureManifest(
        architecture_id=architecture_id,
        architecture_version=architecture_version,
        phase_tags=PHASE_K_REQUIRED_TAGS,
        public_symbols=PHASE_K_REQUIRED_PUBLIC_SYMBOLS,
    )


def validate_phase_k_public_api(module) -> None:
    missing = tuple(
        symbol
        for symbol in PHASE_K_REQUIRED_PUBLIC_SYMBOLS
        if not hasattr(module, symbol)
    )

    if missing:
        raise ValidationError(
            "Phase K public API is incomplete: "
            + ", ".join(missing)
        )
