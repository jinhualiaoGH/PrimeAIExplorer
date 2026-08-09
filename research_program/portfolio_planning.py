from kernel.exceptions import ValidationError
from scientific_campaign.identity import sha256_json
from .contracts import ResearchProgramDefinition
from .portfolio_contracts import ObjectiveCampaignBinding,PortfolioPlanItem,ResearchPortfolioPlan

class ResearchPortfolioPlanner:
    def build_plan(self,program,*,bindings=None,dependencies=(),plan_id=None):
        if not isinstance(program,ResearchProgramDefinition): raise ValidationError("program must be ResearchProgramDefinition.")
        if bindings is None:
            bindings=tuple(ObjectiveCampaignBinding(o.objective_id,t.template_id,t.template_version,1) for o in program.objectives for t in program.campaign_templates)
        bindings=tuple(bindings)
        if not bindings: raise ValidationError("portfolio planner requires at least one binding.")
        keys=[(b.objective_id,b.template_id,b.template_version) for b in bindings]
        if len(keys)!=len(set(keys)): raise ValidationError("objective/campaign bindings must be unique.")
        om={o.objective_id:o for o in program.objectives}; tm={(t.template_id,t.template_version):t for t in program.campaign_templates}
        items=[]
        for ordinal,b in enumerate(sorted(bindings,key=lambda x:(x.objective_id,x.template_id,x.template_version))):
            if b.objective_id not in om: raise ValidationError("binding references unknown research objective.")
            if (b.template_id,b.template_version) not in tm: raise ValidationError("binding references unknown campaign template.")
            o=om[b.objective_id]; t=tm[(b.template_id,b.template_version)]
            seed={"program_sha256":program.program_sha256,"objective_sha256":o.objective_sha256,"template":t.to_dict(),"estimated_runs":b.estimated_runs,"ordinal":ordinal}
            iid="PORTFOLIO-ITEM-"+sha256_json(seed)[:20].upper()
            items.append(PortfolioPlanItem(iid,program.program_id,program.program_sha256,o.objective_id,o.objective_sha256,t,b.estimated_runs,ordinal))
        if len(items)>program.resource_envelope.max_campaigns: raise ValidationError("portfolio plan exceeds program max_campaigns.")
        if sum(x.estimated_runs for x in items)>program.resource_envelope.max_total_runs: raise ValidationError("portfolio plan exceeds program max_total_runs.")
        ids={x.plan_item_id for x in items}
        for dep in dependencies:
            if dep.upstream_plan_item_id not in ids: raise ValidationError("dependency references unknown upstream plan item.")
            if dep.downstream_plan_item_id not in ids: raise ValidationError("dependency references unknown downstream plan item.")
        rid=plan_id.strip() if isinstance(plan_id,str) and plan_id.strip() else "PORTFOLIO-PLAN-"+sha256_json({"program_sha256":program.program_sha256,"item_ids":[x.plan_item_id for x in items],"dependencies":[d.to_dict() for d in sorted(dependencies,key=lambda x:(x.upstream_plan_item_id,x.downstream_plan_item_id,x.kind.value,x.reason))]})[:20].upper()
        return ResearchPortfolioPlan(rid,program.program_id,program.program_sha256,tuple(items),tuple(dependencies))
