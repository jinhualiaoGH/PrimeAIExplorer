from dataclasses import replace
import pytest
from kernel.exceptions import ValidationError
from research_program import *

def obj(i):
    return ResearchObjective(i,f"Objective {i}",(ResearchQuestion("Q-"+i,"Question"),),(SuccessCriterion("C-"+i,"accuracy",CriterionDirection.AT_LEAST,.8),))
def tpl(i): return CampaignTemplateRef(i,"1","campaign")
def prog(max_campaigns=10,max_total_runs=100):
    return ResearchProgramDefinition("PROGRAM-L2","L2",(obj("OBJ-A"),obj("OBJ-B")),(tpl("TPL-A"),tpl("TPL-B")),ResourceEnvelope(max_campaigns,max_total_runs,min(2,max_campaigns)))
def test_default_cartesian():
    p=prog(); plan=ResearchPortfolioPlanner().build_plan(p); assert len(plan.items)==4
def test_plan_sha():
    p=prog(); plan=ResearchPortfolioPlanner().build_plan(p); assert len(plan.plan_sha256)==64
def test_plan_deterministic():
    p=prog(); q=ResearchPortfolioPlanner(); assert q.build_plan(p).plan_sha256==q.build_plan(p).plan_sha256
def test_binding_order_invariant():
    p=prog(); q=ResearchPortfolioPlanner(); b=(ObjectiveCampaignBinding("OBJ-A","TPL-A","1"),ObjectiveCampaignBinding("OBJ-B","TPL-B","1")); assert q.build_plan(p,bindings=b).plan_sha256==q.build_plan(p,bindings=tuple(reversed(b))).plan_sha256
def test_duplicate_binding_rejected():
    p=prog(); b=ObjectiveCampaignBinding("OBJ-A","TPL-A","1")
    with pytest.raises(ValidationError): ResearchPortfolioPlanner().build_plan(p,bindings=(b,b))
def test_unknown_objective_rejected():
    with pytest.raises(ValidationError): ResearchPortfolioPlanner().build_plan(prog(),bindings=(ObjectiveCampaignBinding("X","TPL-A","1"),))
def test_unknown_template_rejected():
    with pytest.raises(ValidationError): ResearchPortfolioPlanner().build_plan(prog(),bindings=(ObjectiveCampaignBinding("OBJ-A","X","1"),))
def test_max_campaigns():
    with pytest.raises(ValidationError): ResearchPortfolioPlanner().build_plan(prog(max_campaigns=2))
def test_max_runs():
    p=prog(max_total_runs=5)
    with pytest.raises(ValidationError): ResearchPortfolioPlanner().build_plan(p,bindings=(ObjectiveCampaignBinding("OBJ-A","TPL-A","1",3),ObjectiveCampaignBinding("OBJ-B","TPL-B","1",3)))
def test_materialize():
    p=prog(); plan=ResearchPortfolioPlanner().build_plan(p); g=CampaignPortfolioMaterializer().materialize(program=p,plan=plan); assert len(g.nodes)==4
def test_portfolio_sha():
    p=prog(); plan=ResearchPortfolioPlanner().build_plan(p); g=CampaignPortfolioMaterializer().materialize(program=p,plan=plan); assert len(g.portfolio_sha256)==64
def test_materialization_deterministic():
    p=prog(); plan=ResearchPortfolioPlanner().build_plan(p); m=CampaignPortfolioMaterializer(); assert m.materialize(program=p,plan=plan).portfolio_sha256==m.materialize(program=p,plan=plan).portfolio_sha256
def test_no_dependencies_one_wave():
    p=prog(); plan=ResearchPortfolioPlanner().build_plan(p); g=CampaignPortfolioMaterializer().materialize(program=p,plan=plan); assert len(g.execution_waves)==1
def test_dependency_two_waves():
    p=prog(); q=ResearchPortfolioPlanner(); b=(ObjectiveCampaignBinding("OBJ-A","TPL-A","1"),ObjectiveCampaignBinding("OBJ-B","TPL-B","1")); base=q.build_plan(p,bindings=b); dep=PortfolioPlanDependency(base.items[0].plan_item_id,base.items[1].plan_item_id,PortfolioDependencyKind.EVIDENCE); plan=q.build_plan(p,bindings=b,dependencies=(dep,)); g=CampaignPortfolioMaterializer().materialize(program=p,plan=plan); assert len(g.execution_waves)==2
def test_dependency_kind_preserved():
    p=prog(); q=ResearchPortfolioPlanner(); b=(ObjectiveCampaignBinding("OBJ-A","TPL-A","1"),ObjectiveCampaignBinding("OBJ-B","TPL-B","1")); base=q.build_plan(p,bindings=b); dep=PortfolioPlanDependency(base.items[0].plan_item_id,base.items[1].plan_item_id,PortfolioDependencyKind.EVIDENCE); g=CampaignPortfolioMaterializer().materialize(program=p,plan=q.build_plan(p,bindings=b,dependencies=(dep,))); assert g.dependencies[0].kind is PortfolioDependencyKind.EVIDENCE
def test_cycle_rejected():
    p=prog(); q=ResearchPortfolioPlanner(); b=(ObjectiveCampaignBinding("OBJ-A","TPL-A","1"),ObjectiveCampaignBinding("OBJ-B","TPL-B","1")); base=q.build_plan(p,bindings=b); a,c=base.items[0].plan_item_id,base.items[1].plan_item_id; plan=q.build_plan(p,bindings=b,dependencies=(PortfolioPlanDependency(a,c),PortfolioPlanDependency(c,a)))
    with pytest.raises(ValidationError): CampaignPortfolioMaterializer().materialize(program=p,plan=plan)
def test_self_dependency_rejected():
    with pytest.raises(ValidationError): PortfolioPlanDependency("X","X")
def test_graph_program_sha():
    p=prog(); plan=ResearchPortfolioPlanner().build_plan(p); g=CampaignPortfolioMaterializer().materialize(program=p,plan=plan); assert g.program_sha256==p.program_sha256
def test_graph_plan_sha():
    p=prog(); plan=ResearchPortfolioPlanner().build_plan(p); g=CampaignPortfolioMaterializer().materialize(program=p,plan=plan); assert g.plan_sha256==plan.plan_sha256
def test_graph_total_runs():
    p=prog(); plan=ResearchPortfolioPlanner().build_plan(p); g=CampaignPortfolioMaterializer().materialize(program=p,plan=plan); assert g.estimated_total_runs==4
def test_plan_to_dict():
    p=prog(); plan=ResearchPortfolioPlanner().build_plan(p); assert plan.to_dict()["plan_sha256"]==plan.plan_sha256
def test_graph_to_dict():
    p=prog(); plan=ResearchPortfolioPlanner().build_plan(p); g=CampaignPortfolioMaterializer().materialize(program=p,plan=plan); assert g.to_dict()["portfolio_sha256"]==g.portfolio_sha256
def test_custom_plan_id_identity_stable():
    p=prog(); q=ResearchPortfolioPlanner(); assert q.build_plan(p,plan_id="A").plan_sha256==q.build_plan(p,plan_id="B").plan_sha256
def test_custom_portfolio_id_identity_stable():
    p=prog(); plan=ResearchPortfolioPlanner().build_plan(p); m=CampaignPortfolioMaterializer(); assert m.materialize(program=p,plan=plan,portfolio_id="A").portfolio_sha256==m.materialize(program=p,plan=plan,portfolio_id="B").portfolio_sha256
def test_binding_sha():
    assert len(ObjectiveCampaignBinding("OBJ-A","TPL-A","1").binding_sha256)==64
def test_binding_runs_positive():
    with pytest.raises(ValidationError): ObjectiveCampaignBinding("OBJ-A","TPL-A","1",0)
def test_program_mismatch():
    p=prog(); plan=ResearchPortfolioPlanner().build_plan(p)
    with pytest.raises(ValidationError): CampaignPortfolioMaterializer().materialize(program=replace(p,program_id="OTHER"),plan=plan)
def test_dependency_order_invariant():
    p=prog(); q=ResearchPortfolioPlanner(); b=(ObjectiveCampaignBinding("OBJ-A","TPL-A","1"),ObjectiveCampaignBinding("OBJ-A","TPL-B","1"),ObjectiveCampaignBinding("OBJ-B","TPL-B","1")); base=q.build_plan(p,bindings=b); a,c,d=[x.plan_item_id for x in base.items]; deps=(PortfolioPlanDependency(a,d),PortfolioPlanDependency(c,d)); assert q.build_plan(p,bindings=b,dependencies=deps).plan_sha256==q.build_plan(p,bindings=b,dependencies=tuple(reversed(deps))).plan_sha256
def test_wave_indices_contiguous():
    p=prog(); q=ResearchPortfolioPlanner(); b=(ObjectiveCampaignBinding("OBJ-A","TPL-A","1"),ObjectiveCampaignBinding("OBJ-B","TPL-B","1")); base=q.build_plan(p,bindings=b); dep=PortfolioPlanDependency(base.items[0].plan_item_id,base.items[1].plan_item_id); g=CampaignPortfolioMaterializer().materialize(program=p,plan=q.build_plan(p,bindings=b,dependencies=(dep,))); assert [w.wave_index for w in g.execution_waves]==list(range(len(g.execution_waves)))
def test_node_ids_stable():
    p=prog(); plan=ResearchPortfolioPlanner().build_plan(p); m=CampaignPortfolioMaterializer(); assert [n.node_id for n in m.materialize(program=p,plan=plan).nodes]==[n.node_id for n in m.materialize(program=p,plan=plan).nodes]
