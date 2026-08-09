from __future__ import annotations
from dataclasses import dataclass
from enum import Enum
from typing import Any
from kernel.exceptions import ValidationError
from scientific_campaign.identity import sha256_json
from .contracts import CampaignTemplateRef

def _text(n,v):
    if not isinstance(v,str) or not v.strip(): raise ValidationError(f"{n} must be a non-empty string.")
    return v.strip()
def _sha(n,v):
    v=_text(n,v).lower()
    if len(v)!=64 or any(c not in "0123456789abcdef" for c in v): raise ValidationError(f"{n} must be a 64-character hexadecimal digest.")
    return v
def _pos(n,v):
    if isinstance(v,bool) or not isinstance(v,int) or v<=0: raise ValidationError(f"{n} must be a positive integer.")
    return v
def _nonneg(n,v):
    if isinstance(v,bool) or not isinstance(v,int) or v<0: raise ValidationError(f"{n} must be a non-negative integer.")
    return v

class PortfolioDependencyKind(str,Enum):
    HARD="hard"; EVIDENCE="evidence"; SEQUENTIAL="sequential"

@dataclass(frozen=True,slots=True)
class ObjectiveCampaignBinding:
    objective_id:str; template_id:str; template_version:str; estimated_runs:int=1
    def __post_init__(self):
        for n in ("objective_id","template_id","template_version"): object.__setattr__(self,n,_text(n,getattr(self,n)))
        object.__setattr__(self,"estimated_runs",_pos("estimated_runs",self.estimated_runs))
    def to_dict(self): return {"objective_id":self.objective_id,"template_id":self.template_id,"template_version":self.template_version,"estimated_runs":self.estimated_runs}
    @property
    def binding_sha256(self): return sha256_json({"schema_version":"l2.0",**self.to_dict()})

@dataclass(frozen=True,slots=True)
class PortfolioPlanItem:
    plan_item_id:str; program_id:str; program_sha256:str; objective_id:str; objective_sha256:str; template:CampaignTemplateRef; estimated_runs:int; ordinal:int
    def __post_init__(self):
        for n in ("plan_item_id","program_id","objective_id"): object.__setattr__(self,n,_text(n,getattr(self,n)))
        for n in ("program_sha256","objective_sha256"): object.__setattr__(self,n,_sha(n,getattr(self,n)))
        if not isinstance(self.template,CampaignTemplateRef): raise ValidationError("template must be CampaignTemplateRef.")
        object.__setattr__(self,"estimated_runs",_pos("estimated_runs",self.estimated_runs)); object.__setattr__(self,"ordinal",_nonneg("ordinal",self.ordinal))
    def to_dict(self): return {"plan_item_id":self.plan_item_id,"program_id":self.program_id,"program_sha256":self.program_sha256,"objective_id":self.objective_id,"objective_sha256":self.objective_sha256,"template":self.template.to_dict(),"estimated_runs":self.estimated_runs,"ordinal":self.ordinal}
    @property
    def plan_item_sha256(self): return sha256_json({"schema_version":"l2.0",**self.to_dict()})

@dataclass(frozen=True,slots=True)
class PortfolioPlanDependency:
    upstream_plan_item_id:str; downstream_plan_item_id:str; kind:PortfolioDependencyKind=PortfolioDependencyKind.HARD; reason:str=""
    def __post_init__(self):
        for n in ("upstream_plan_item_id","downstream_plan_item_id"): object.__setattr__(self,n,_text(n,getattr(self,n)))
        if self.upstream_plan_item_id==self.downstream_plan_item_id: raise ValidationError("portfolio dependency cannot reference the same plan item.")
        if not isinstance(self.kind,PortfolioDependencyKind): raise ValidationError("kind must be PortfolioDependencyKind.")
        object.__setattr__(self,"reason",self.reason.strip())
    def to_dict(self): return {"upstream_plan_item_id":self.upstream_plan_item_id,"downstream_plan_item_id":self.downstream_plan_item_id,"kind":self.kind.value,"reason":self.reason}

@dataclass(frozen=True,slots=True)
class ResearchPortfolioPlan:
    plan_id:str; program_id:str; program_sha256:str; items:tuple[PortfolioPlanItem,...]; dependencies:tuple[PortfolioPlanDependency,...]=()
    def __post_init__(self):
        object.__setattr__(self,"plan_id",_text("plan_id",self.plan_id)); object.__setattr__(self,"program_id",_text("program_id",self.program_id)); object.__setattr__(self,"program_sha256",_sha("program_sha256",self.program_sha256))
        items=tuple(sorted(self.items,key=lambda x:(x.ordinal,x.plan_item_id))); deps=tuple(sorted(self.dependencies,key=lambda x:(x.upstream_plan_item_id,x.downstream_plan_item_id,x.kind.value,x.reason)))
        if not items or any(not isinstance(x,PortfolioPlanItem) for x in items): raise ValidationError("research portfolio plan requires PortfolioPlanItem values.")
        if any(not isinstance(x,PortfolioPlanDependency) for x in deps): raise ValidationError("dependencies must contain PortfolioPlanDependency values.")
        ids=[x.plan_item_id for x in items]
        if len(ids)!=len(set(ids)): raise ValidationError("portfolio plan item IDs must be unique.")
        object.__setattr__(self,"items",items); object.__setattr__(self,"dependencies",deps)
    @property
    def estimated_total_runs(self): return sum(x.estimated_runs for x in self.items)
    def identity_payload(self): return {"schema_version":"l2.0","program_id":self.program_id,"program_sha256":self.program_sha256,"items":[x.to_dict() for x in self.items],"dependencies":[x.to_dict() for x in self.dependencies]}
    @property
    def plan_sha256(self): return sha256_json(self.identity_payload())
    def to_dict(self): return {**self.identity_payload(),"plan_id":self.plan_id,"estimated_total_runs":self.estimated_total_runs,"plan_sha256":self.plan_sha256}

@dataclass(frozen=True,slots=True)
class PortfolioCampaignNode:
    node_id:str; plan_item_id:str; program_id:str; program_sha256:str; objective_id:str; objective_sha256:str; template:CampaignTemplateRef; estimated_runs:int; ordinal:int
    def to_dict(self): return {"node_id":self.node_id,"plan_item_id":self.plan_item_id,"program_id":self.program_id,"program_sha256":self.program_sha256,"objective_id":self.objective_id,"objective_sha256":self.objective_sha256,"template":self.template.to_dict(),"estimated_runs":self.estimated_runs,"ordinal":self.ordinal}

@dataclass(frozen=True,slots=True)
class CampaignDependency:
    upstream_node_id:str; downstream_node_id:str; kind:PortfolioDependencyKind=PortfolioDependencyKind.HARD; reason:str=""
    def __post_init__(self):
        if self.upstream_node_id==self.downstream_node_id: raise ValidationError("campaign dependency cannot reference the same node.")
    def to_dict(self): return {"upstream_node_id":self.upstream_node_id,"downstream_node_id":self.downstream_node_id,"kind":self.kind.value,"reason":self.reason}

@dataclass(frozen=True,slots=True)
class PortfolioExecutionWave:
    wave_index:int; node_ids:tuple[str,...]
    def __post_init__(self):
        object.__setattr__(self,"wave_index",_nonneg("wave_index",self.wave_index)); ids=tuple(sorted(set(self.node_ids)))
        if not ids: raise ValidationError("portfolio execution wave requires node IDs.")
        object.__setattr__(self,"node_ids",ids)
    def to_dict(self): return {"wave_index":self.wave_index,"node_ids":list(self.node_ids)}

@dataclass(frozen=True,slots=True)
class CampaignPortfolioGraph:
    portfolio_id:str; program_id:str; program_sha256:str; plan_sha256:str; nodes:tuple[PortfolioCampaignNode,...]; dependencies:tuple[CampaignDependency,...]; execution_waves:tuple[PortfolioExecutionWave,...]
    def __post_init__(self):
        object.__setattr__(self,"portfolio_id",_text("portfolio_id",self.portfolio_id)); object.__setattr__(self,"program_id",_text("program_id",self.program_id)); object.__setattr__(self,"program_sha256",_sha("program_sha256",self.program_sha256)); object.__setattr__(self,"plan_sha256",_sha("plan_sha256",self.plan_sha256))
        nodes=tuple(sorted(self.nodes,key=lambda x:(x.ordinal,x.node_id))); deps=tuple(sorted(self.dependencies,key=lambda x:(x.upstream_node_id,x.downstream_node_id,x.kind.value,x.reason))); waves=tuple(sorted(self.execution_waves,key=lambda x:x.wave_index))
        if not nodes: raise ValidationError("campaign portfolio graph requires nodes.")
        ids=[x.node_id for x in nodes]
        if len(ids)!=len(set(ids)): raise ValidationError("campaign portfolio node IDs must be unique.")
        object.__setattr__(self,"nodes",nodes); object.__setattr__(self,"dependencies",deps); object.__setattr__(self,"execution_waves",waves)
    @property
    def estimated_total_runs(self): return sum(x.estimated_runs for x in self.nodes)
    def identity_payload(self): return {"schema_version":"l2.0","program_id":self.program_id,"program_sha256":self.program_sha256,"plan_sha256":self.plan_sha256,"nodes":[x.to_dict() for x in self.nodes],"dependencies":[x.to_dict() for x in self.dependencies],"execution_waves":[x.to_dict() for x in self.execution_waves]}
    @property
    def portfolio_sha256(self): return sha256_json(self.identity_payload())
    def to_dict(self): return {**self.identity_payload(),"portfolio_id":self.portfolio_id,"estimated_total_runs":self.estimated_total_runs,"portfolio_sha256":self.portfolio_sha256}
