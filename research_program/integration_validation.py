from __future__ import annotations

from kernel.exceptions import ValidationError

from .contracts import ResearchProgramDefinition
from .portfolio_contracts import CampaignPortfolioGraph
from .cycle_contracts import AutonomousResearchCycleResult


def validate_cycle_lineage(
    *,
    program: ResearchProgramDefinition,
    graph: CampaignPortfolioGraph,
    cycles: tuple[AutonomousResearchCycleResult, ...],
) -> None:
    if graph.program_id != program.program_id:
        raise ValidationError(
            "portfolio graph program ID mismatch."
        )
    if graph.program_sha256 != program.program_sha256:
        raise ValidationError(
            "portfolio graph program SHA mismatch."
        )

    previous_cycle_sha256 = None

    for expected_index, cycle in enumerate(cycles):
        if not isinstance(cycle, AutonomousResearchCycleResult):
            raise ValidationError(
                "cycles must contain AutonomousResearchCycleResult values."
            )

        if cycle.program_id != program.program_id:
            raise ValidationError(
                "cycle program ID mismatch."
            )
        if cycle.program_sha256 != program.program_sha256:
            raise ValidationError(
                "cycle program SHA mismatch."
            )
        if cycle.portfolio_sha256 != graph.portfolio_sha256:
            raise ValidationError(
                "cycle portfolio SHA mismatch."
            )

        record = cycle.record

        if record.cycle_index != expected_index:
            raise ValidationError(
                "cycle indexes must be contiguous from zero."
            )

        if record.previous_cycle_sha256 != previous_cycle_sha256:
            raise ValidationError(
                "cycle previous SHA lineage mismatch."
            )

        if record.program_sha256 != program.program_sha256:
            raise ValidationError(
                "cycle record program SHA mismatch."
            )
        if record.portfolio_sha256 != graph.portfolio_sha256:
            raise ValidationError(
                "cycle record portfolio SHA mismatch."
            )

        previous_cycle_sha256 = record.cycle_sha256


def validate_phase_l_public_api(module) -> None:
    required = (
        "ResearchProgramDefinition",
        "ResearchPortfolioPlanner",
        "CampaignPortfolioMaterializer",
        "BudgetAwarePortfolioScheduler",
        "AutonomousCampaignSelector",
        "EvidenceFeedbackEngine",
        "AdaptivePortfolioReplanner",
        "AutonomousResearchCycleOrchestrator",
        "ResearchProgramArchitectureSnapshot",
        "validate_cycle_lineage",
        "validate_phase_l_public_api",
    )

    for name in required:
        if not hasattr(module, name):
            raise ValidationError(
                f"Phase L public API is missing {name}."
            )

        exported = getattr(module, "__all__", ())
        if name not in exported:
            raise ValidationError(
                f"Phase L public API does not export {name}."
            )
