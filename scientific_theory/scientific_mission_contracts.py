from __future__ import annotations
from dataclasses import dataclass
from enum import Enum
from hashlib import sha256
import json
from typing import Mapping, Tuple

class ProgramPortfolioState(str, Enum):
    PROPOSED='proposed'; ACTIVE='active'; PAUSED='paused'; DEFERRED='deferred'; RETIRED='retired'
class ScientificMissionState(str, Enum):
    PLANNED='planned'; ACTIVE='active'; PAUSED='paused'; COMPLETED='completed'; STOPPED='stopped'; CANCELLED='cancelled'
class ScientificMissionEventKind(str, Enum):
    REGISTERED='registered'; STARTED='started'; PORTFOLIO_ADAPTED='portfolio_adapted'; PROGRAM_STATE_CHANGED='program_state_changed'; PAUSED='paused'; RESUMED='resumed'; COMPLETED='completed'; STOPPED='stopped'; CANCELLED='cancelled'

@dataclass(frozen=True)
class ScientificMissionPolicy:
    minimum_active_programs:int=1
    maximum_active_programs:int|None=None
    maximum_total_allocation:float|None=None
    strategic_value_weight:float=1.0
    portfolio_diversity_weight:float=1.0
    memory_support_weight:float=1.0
    coordination_value_weight:float=1.0
    cost_weight:float=0.0
    allow_pause_resume:bool=True
    def __post_init__(self):
        if self.minimum_active_programs<0: raise ValueError('minimum_active_programs must be >= 0.')
        if self.maximum_active_programs is not None and self.maximum_active_programs<self.minimum_active_programs: raise ValueError('maximum_active_programs must be >= minimum_active_programs.')
        if self.maximum_total_allocation is not None and self.maximum_total_allocation<0: raise ValueError('maximum_total_allocation must be >= 0.')
        for n,v in (('strategic_value_weight',self.strategic_value_weight),('portfolio_diversity_weight',self.portfolio_diversity_weight),('memory_support_weight',self.memory_support_weight),('coordination_value_weight',self.coordination_value_weight),('cost_weight',self.cost_weight)):
            if v<0: raise ValueError(f'{n} must be >= 0.')

@dataclass(frozen=True)
class ScientificProgramPortfolioEntry:
    program_id:str
    objective:str
    state:ProgramPortfolioState=ProgramPortfolioState.PROPOSED
    strategic_value:float=0.0
    diversity_value:float=0.0
    memory_support:float=0.0
    coordination_value:float=0.0
    estimated_allocation:float=0.0
    portfolio_score:float|None=None
    domains:Tuple[str,...]=()
    complementary_program_ids:Tuple[str,...]=()
    metadata:Tuple[Tuple[str,str],...]=()
    def __post_init__(self):
        if not self.program_id.strip(): raise ValueError('program_id must be non-empty.')
        if not self.objective.strip(): raise ValueError('objective must be non-empty.')
        for n,v in (('strategic_value',self.strategic_value),('diversity_value',self.diversity_value),('memory_support',self.memory_support),('coordination_value',self.coordination_value),('estimated_allocation',self.estimated_allocation)):
            if v<0: raise ValueError(f'{n} must be >= 0.')
        if len(set(self.domains))!=len(self.domains): raise ValueError('domains must be unique.')
        if len(set(self.complementary_program_ids))!=len(self.complementary_program_ids): raise ValueError('complementary_program_ids must be unique.')
        if self.program_id in self.complementary_program_ids: raise ValueError('program cannot be complementary with itself.')

@dataclass(frozen=True)
class ScientificMissionEvent:
    sequence:int; kind:ScientificMissionEventKind; subject_id:str; detail:str; parent_event_sha256:str|None; event_sha256:str
    @staticmethod
    def build(*,sequence,kind,subject_id,detail,parent_event_sha256):
        payload={'sequence':sequence,'kind':kind.value,'subject_id':subject_id,'detail':detail,'parent_event_sha256':parent_event_sha256}
        d=sha256(json.dumps(payload,sort_keys=True,separators=(',',':')).encode()).hexdigest()
        return ScientificMissionEvent(sequence,kind,subject_id,detail,parent_event_sha256,d)

@dataclass(frozen=True)
class ScientificMissionRecord:
    mission_id:str
    program_memory_sha256:str
    state:ScientificMissionState
    programs:Tuple[ScientificProgramPortfolioEntry,...]
    events:Tuple[ScientificMissionEvent,...]=()
    mission_sha256:str=''
    def program_map(self)->Mapping[str,ScientificProgramPortfolioEntry]: return {p.program_id:p for p in self.programs}

@dataclass(frozen=True)
class ScientificMissionMetrics:
    program_count:int; active_count:int; paused_count:int; deferred_count:int; retired_count:int; active_total_allocation:float; active_domain_count:int; mean_active_portfolio_score:float|None

@dataclass(frozen=True)
class MissionPortfolioAdaptationResult:
    mission:ScientificMissionRecord
    active_program_ids:Tuple[str,...]
    deferred_program_ids:Tuple[str,...]
    metrics:ScientificMissionMetrics
