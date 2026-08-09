from kernel.exceptions import ValidationError
from scientific_campaign.identity import sha256_json
from .contracts import ResearchProgramDefinition
from .portfolio_contracts import CampaignDependency,CampaignPortfolioGraph,PortfolioCampaignNode,ResearchPortfolioPlan
from .portfolio_validation import topological_waves

class CampaignPortfolioMaterializer:
    def materialize(self,*,program,plan,portfolio_id=None):
        if not isinstance(program,ResearchProgramDefinition): raise ValidationError("program must be ResearchProgramDefinition.")
        if not isinstance(plan,ResearchPortfolioPlan): raise ValidationError("plan must be ResearchPortfolioPlan.")
        if plan.program_id!=program.program_id or plan.program_sha256!=program.program_sha256: raise ValidationError("portfolio plan does not belong to research program.")
        nodes=[]
        for item in plan.items:
            nid="PORTFOLIO-NODE-"+sha256_json({"program_sha256":program.program_sha256,"plan_sha256":plan.plan_sha256,"plan_item_sha256":item.plan_item_sha256})[:20].upper()
            nodes.append(PortfolioCampaignNode(nid,item.plan_item_id,item.program_id,item.program_sha256,item.objective_id,item.objective_sha256,item.template,item.estimated_runs,item.ordinal))
        by_item={n.plan_item_id:n for n in nodes}
        deps=tuple(CampaignDependency(by_item[d.upstream_plan_item_id].node_id,by_item[d.downstream_plan_item_id].node_id,d.kind,d.reason) for d in plan.dependencies)
        waves=topological_waves(node_ids=tuple(n.node_id for n in nodes),dependencies=deps)
        pid=portfolio_id.strip() if isinstance(portfolio_id,str) and portfolio_id.strip() else "PORTFOLIO-"+sha256_json({"program_sha256":program.program_sha256,"plan_sha256":plan.plan_sha256,"node_ids":[n.node_id for n in nodes],"dependencies":[d.to_dict() for d in deps]})[:20].upper()
        return CampaignPortfolioGraph(pid,program.program_id,program.program_sha256,plan.plan_sha256,tuple(nodes),deps,waves)
