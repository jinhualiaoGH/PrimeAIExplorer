from __future__ import annotations

from kernel.exceptions import ValidationError

from .contracts import ResearchProgramDefinition
from .portfolio_contracts import CampaignPortfolioGraph
from .cycle_contracts import AutonomousResearchCycleResult
from .integration_contracts import ResearchProgramArchitectureSnapshot
from .integration_validation import validate_cycle_lineage


class PhaseLArchitectureFreezer:
    def freeze(
        self,
        *,
        program: ResearchProgramDefinition,
        graph: CampaignPortfolioGraph,
        cycles: tuple[AutonomousResearchCycleResult, ...],
    ) -> ResearchProgramArchitectureSnapshot:
        if not isinstance(program, ResearchProgramDefinition):
            raise ValidationError(
                "program must be ResearchProgramDefinition."
            )
        if not isinstance(graph, CampaignPortfolioGraph):
            raise ValidationError(
                "graph must be CampaignPortfolioGraph."
            )

        cycles = tuple(cycles)

        if not cycles:
            raise ValidationError(
                "Phase L architecture freeze requires at least one cycle."
            )

        validate_cycle_lineage(
            program=program,
            graph=graph,
            cycles=cycles,
        )

        final = cycles[-1]

        return ResearchProgramArchitectureSnapshot(
            program_id=program.program_id,
            program_sha256=program.program_sha256,
            portfolio_sha256=graph.portfolio_sha256,
            cycle_sha256s=tuple(
                item.record.cycle_sha256
                for item in cycles
            ),
            cycle_result_sha256s=tuple(
                item.result_sha256
                for item in cycles
            ),
            final_active_node_ids=final.active_node_ids,
            final_retired_node_ids=final.retired_node_ids,
        )
