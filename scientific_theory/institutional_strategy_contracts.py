from __future__ import annotations
from dataclasses import dataclass
from enum import Enum
from hashlib import sha256
import json
from typing import Mapping, Tuple

class InstitutionalStrategyState(str, Enum):
    DRAFT="draft"; ACTIVE="active"; ADAPTING="adapting"; PAUSED="paused"; SUPERSEDED="superseded"; RETIRED="retired"

class StrategicObjectiveState(str, Enum):
    PROPOSED="proposed"; ACTIVE="active"; DEFERRED="deferred"; COMPLETED="completed"; RETIRED="retired"

class InstitutionalAdaptationKind(str, Enum):
    CONTINUE="continue"; REBALANCE="rebalance"; EXPAND="expand"; CONTRACT="contract"; PAUSE="pause"; RETIRE="retire"

class InstitutionalStrategyEventKind(str, Enum):
    REGISTERED="registered"; ACTIVATED="activated"; OBJECTIVES_ADAPTED="objectives_adapted"; ADAPTATION_PROPOSED="adaptation_proposed"; ADAPTATION_APPLIED="adaptation_applied"; PAUSED="paused"; RESUMED="resumed"; SUPERSEDED="superseded"; RETIRED="retired"

@dataclass(frozen=True)
class InstitutionalStrategyPolicy:
    minimum_active_objectives:int=1
    maximum_active_objectives:int|None=None
    maximum_total_allocation:float|None=None
    evidence_weight:float=1.0
    institutional_alignment_weight:float=1.0
    novelty_weight:float=1.0
    resilience_weight:float=1.0
    coordination_weight:float=1.0
    cost_weight:float=0.0
    minimum_supporting_missions_for_change:int=2
    allow_pause_resume:bool=True
    def __post_init__(self):
        if self.minimum_active_objectives < 0: raise ValueError("minimum_active_objectives must be >= 0.")
        if self.maximum_active_objectives is not None and self.maximum_active_objectives < self.minimum_active_objectives: raise ValueError("maximum_active_objectives must be >= minimum_active_objectives.")
        if self.maximum_total_allocation is not None and self.maximum_total_allocation < 0: raise ValueError("maximum_total_allocation must be >= 0.")
        if self.minimum_supporting_missions_for_change < 1: raise ValueError("minimum_supporting_missions_for_change must be >= 1.")
        for n,v in (
            ("evidence_weight",self.evidence_weight),("institutional_alignment_weight",self.institutional_alignment_weight),
            ("novelty_weight",self.novelty_weight),("resilience_weight",self.resilience_weight),
            ("coordination_weight",self.coordination_weight),("cost_weight",self.cost_weight)
        ):
            if v < 0: raise ValueError(f"{n} must be >= 0.")

@dataclass(frozen=True)
class StrategicObjective:
    objective_id:str
    description:str
    state:StrategicObjectiveState=StrategicObjectiveState.PROPOSED
    evidence_support:float=0.0
    institutional_alignment:float=0.0
    novelty_value:float=0.0
    resilience_value:float=0.0
    coordination_value:float=0.0
    estimated_allocation:float=0.0
    objective_score:float|None=None
    supporting_mission_ids:Tuple[str,...]=()
    preferred_domains:Tuple[str,...]=()
    avoid_domains:Tuple[str,...]=()
    metadata:Tuple[Tuple[str,str],...]=()
    def __post_init__(self):
        if not self.objective_id.strip(): raise ValueError("objective_id must be non-empty.")
        if not self.description.strip(): raise ValueError("description must be non-empty.")
        for n,v in (("evidence_support",self.evidence_support),("institutional_alignment",self.institutional_alignment),("novelty_value",self.novelty_value),("resilience_value",self.resilience_value),("coordination_value",self.coordination_value),("estimated_allocation",self.estimated_allocation)):
            if v < 0: raise ValueError(f"{n} must be >= 0.")
        if len(set(self.supporting_mission_ids)) != len(self.supporting_mission_ids): raise ValueError("supporting_mission_ids must be unique.")
        if set(self.preferred_domains) & set(self.avoid_domains): raise ValueError("preferred_domains and avoid_domains must be disjoint.")

@dataclass(frozen=True)
class InstitutionalAdaptationProposal:
    proposal_id:str
    kind:InstitutionalAdaptationKind
    rationale:str
    supporting_mission_ids:Tuple[str,...]
    target_objective_ids:Tuple[str,...]=()
    proposed_allocation_delta:float=0.0
    proposal_sha256:str=""
    @staticmethod
    def build(*,proposal_id,kind,rationale,supporting_mission_ids,target_objective_ids=(),proposed_allocation_delta=0.0):
        if not proposal_id.strip(): raise ValueError("proposal_id must be non-empty.")
        if not rationale.strip(): raise ValueError("rationale must be non-empty.")
        if len(set(supporting_mission_ids)) != len(supporting_mission_ids): raise ValueError("supporting_mission_ids must be unique.")
        if len(set(target_objective_ids)) != len(target_objective_ids): raise ValueError("target_objective_ids must be unique.")
        payload={"proposal_id":proposal_id,"kind":kind.value,"rationale":rationale,"supporting_mission_ids":list(supporting_mission_ids),"target_objective_ids":list(target_objective_ids),"proposed_allocation_delta":proposed_allocation_delta}
        digest=sha256(json.dumps(payload,sort_keys=True,separators=(",",":")).encode()).hexdigest()
        return InstitutionalAdaptationProposal(proposal_id,kind,rationale,tuple(supporting_mission_ids),tuple(target_objective_ids),proposed_allocation_delta,digest)

@dataclass(frozen=True)
class InstitutionalStrategyEvent:
    sequence:int
    kind:InstitutionalStrategyEventKind
    subject_id:str
    detail:str
    parent_event_sha256:str|None
    event_sha256:str
    @staticmethod
    def build(*,sequence,kind,subject_id,detail,parent_event_sha256):
        payload={"sequence":sequence,"kind":kind.value,"subject_id":subject_id,"detail":detail,"parent_event_sha256":parent_event_sha256}
        digest=sha256(json.dumps(payload,sort_keys=True,separators=(",",":")).encode()).hexdigest()
        return InstitutionalStrategyEvent(sequence,kind,subject_id,detail,parent_event_sha256,digest)

@dataclass(frozen=True)
class InstitutionalStrategyRecord:
    strategy_id:str
    institution_sha256:str
    state:InstitutionalStrategyState
    objectives:Tuple[StrategicObjective,...]
    proposals:Tuple[InstitutionalAdaptationProposal,...]=()
    events:Tuple[InstitutionalStrategyEvent,...]=()
    strategy_sha256:str=""
    def objective_map(self)->Mapping[str,StrategicObjective]: return {x.objective_id:x for x in self.objectives}
    def proposal_map(self)->Mapping[str,InstitutionalAdaptationProposal]: return {x.proposal_id:x for x in self.proposals}

@dataclass(frozen=True)
class InstitutionalStrategyMetrics:
    objective_count:int
    active_count:int
    deferred_count:int
    completed_count:int
    retired_count:int
    active_total_allocation:float
    active_domain_count:int
    mean_active_objective_score:float|None
    proposal_count:int

@dataclass(frozen=True)
class InstitutionalObjectiveAdaptationResult:
    strategy:InstitutionalStrategyRecord
    active_objective_ids:Tuple[str,...]
    deferred_objective_ids:Tuple[str,...]
    metrics:InstitutionalStrategyMetrics
