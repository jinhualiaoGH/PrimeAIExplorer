from __future__ import annotations
from dataclasses import replace
from hashlib import sha256
import json
from statistics import mean
from .scientific_mission_contracts import *

class ScientificMissionEngine:
    def register(self,*,mission_id,program_memory_sha256,programs,reason='scientific mission registered'):
        if not mission_id.strip(): raise ValueError('mission_id must be non-empty.')
        if not program_memory_sha256.strip(): raise ValueError('program_memory_sha256 must be non-empty.')
        if not programs: raise ValueError('scientific mission must contain at least one program.')
        ordered=tuple(sorted(programs,key=lambda p:p.program_id)); ids=[p.program_id for p in ordered]
        if len(ids)!=len(set(ids)): raise ValueError('duplicate program_id in scientific mission.')
        known=set(ids)
        for p in ordered:
            unknown=set(p.complementary_program_ids)-known
            if unknown: raise ValueError('unknown complementary program(s): '+','.join(sorted(unknown)))
        rec=ScientificMissionRecord(mission_id,program_memory_sha256,ScientificMissionState.PLANNED,ordered)
        return self._event(rec,ScientificMissionEventKind.REGISTERED,mission_id,reason)
    def start(self,*,mission,reason='scientific mission started'):
        if mission.state is not ScientificMissionState.PLANNED: raise ValueError('only planned scientific mission can start.')
        return self._event(replace(mission,state=ScientificMissionState.ACTIVE),ScientificMissionEventKind.STARTED,mission.mission_id,reason)
    def pause(self,*,mission,policy=None,reason='scientific mission paused'):
        policy=policy or ScientificMissionPolicy()
        if not policy.allow_pause_resume: raise ValueError('policy does not allow pause/resume.')
        if mission.state is not ScientificMissionState.ACTIVE: raise ValueError('only active scientific mission can pause.')
        return self._event(replace(mission,state=ScientificMissionState.PAUSED),ScientificMissionEventKind.PAUSED,mission.mission_id,reason)
    def resume(self,*,mission,policy=None,reason='scientific mission resumed'):
        policy=policy or ScientificMissionPolicy()
        if not policy.allow_pause_resume: raise ValueError('policy does not allow pause/resume.')
        if mission.state is not ScientificMissionState.PAUSED: raise ValueError('only paused scientific mission can resume.')
        return self._event(replace(mission,state=ScientificMissionState.ACTIVE),ScientificMissionEventKind.RESUMED,mission.mission_id,reason)
    @staticmethod
    def calculate_portfolio_score(*,strategic_value,diversity_value,memory_support,coordination_value,estimated_allocation,policy=None):
        policy=policy or ScientificMissionPolicy()
        return policy.strategic_value_weight*strategic_value+policy.portfolio_diversity_weight*diversity_value+policy.memory_support_weight*memory_support+policy.coordination_value_weight*coordination_value-policy.cost_weight*estimated_allocation
    def adapt_portfolio(self,*,mission,policy=None,reason='mission-level scientific program portfolio adapted'):
        policy=policy or ScientificMissionPolicy()
        if mission.state not in {ScientificMissionState.PLANNED,ScientificMissionState.ACTIVE,ScientificMissionState.PAUSED}: raise ValueError('mission state does not allow portfolio adaptation.')
        scored=[]
        for p in mission.programs:
            if p.state is ProgramPortfolioState.RETIRED: scored.append(p); continue
            s=self.calculate_portfolio_score(strategic_value=p.strategic_value,diversity_value=p.diversity_value,memory_support=p.memory_support,coordination_value=p.coordination_value,estimated_allocation=p.estimated_allocation,policy=policy)
            scored.append(replace(p,portfolio_score=s))
        ranked=sorted([p for p in scored if p.state is not ProgramPortfolioState.RETIRED],key=lambda p:(-float(p.portfolio_score),p.program_id))
        selected=[]; allocation=0.0
        for p in ranked:
            if policy.maximum_active_programs is not None and len(selected)>=policy.maximum_active_programs: break
            cand=allocation+p.estimated_allocation
            if policy.maximum_total_allocation is not None and cand>policy.maximum_total_allocation: continue
            selected.append(p.program_id); allocation=cand
        if len(selected)<policy.minimum_active_programs: raise ValueError('portfolio adaptation cannot satisfy minimum_active_programs.')
        ss=set(selected); deferred=[]; updated=[]
        for p in scored:
            if p.state is ProgramPortfolioState.RETIRED: updated.append(p)
            elif p.program_id in ss: updated.append(replace(p,state=ProgramPortfolioState.ACTIVE))
            else: updated.append(replace(p,state=ProgramPortfolioState.DEFERRED)); deferred.append(p.program_id)
        m=replace(mission,programs=tuple(sorted(updated,key=lambda p:p.program_id)))
        m=self._event(m,ScientificMissionEventKind.PORTFOLIO_ADAPTED,mission.mission_id,f'{reason}; active={",".join(sorted(selected))}; allocation={allocation!r}')
        return MissionPortfolioAdaptationResult(m,tuple(sorted(selected)),tuple(sorted(deferred)),self.metrics(m))
    def change_program_state(self,*,mission,program_id,to_state,reason,policy=None):
        policy=policy or ScientificMissionPolicy(); p=self._require(mission,program_id)
        if p.state is ProgramPortfolioState.RETIRED and to_state is not ProgramPortfolioState.RETIRED: raise ValueError('retired scientific program is terminal.')
        cand=replace(mission,programs=self._replace(mission.programs,replace(p,state=to_state)))
        active=sum(x.state is ProgramPortfolioState.ACTIVE for x in cand.programs)
        if mission.state is ScientificMissionState.ACTIVE and active<policy.minimum_active_programs: raise ValueError('operation would violate minimum_active_programs.')
        return self._event(cand,ScientificMissionEventKind.PROGRAM_STATE_CHANGED,program_id,f'{p.state.value}->{to_state.value}: {reason}')
    def complete(self,*,mission,reason='scientific mission completed'):
        if mission.state not in {ScientificMissionState.ACTIVE,ScientificMissionState.PAUSED}: raise ValueError('only active or paused mission can complete.')
        return self._event(replace(mission,state=ScientificMissionState.COMPLETED),ScientificMissionEventKind.COMPLETED,mission.mission_id,reason)
    def stop(self,*,mission,reason):
        if mission.state not in {ScientificMissionState.ACTIVE,ScientificMissionState.PAUSED}: raise ValueError('only active or paused mission can stop.')
        return self._event(replace(mission,state=ScientificMissionState.STOPPED),ScientificMissionEventKind.STOPPED,mission.mission_id,reason)
    def cancel(self,*,mission,reason):
        if mission.state in {ScientificMissionState.COMPLETED,ScientificMissionState.CANCELLED}: raise ValueError('completed/cancelled mission cannot be cancelled.')
        return self._event(replace(mission,state=ScientificMissionState.CANCELLED),ScientificMissionEventKind.CANCELLED,mission.mission_id,reason)
    def metrics(self,mission):
        active=[p for p in mission.programs if p.state is ProgramPortfolioState.ACTIVE]
        scores=[float(p.portfolio_score) for p in active if p.portfolio_score is not None]
        domains={d for p in active for d in p.domains}
        return ScientificMissionMetrics(len(mission.programs),len(active),sum(p.state is ProgramPortfolioState.PAUSED for p in mission.programs),sum(p.state is ProgramPortfolioState.DEFERRED for p in mission.programs),sum(p.state is ProgramPortfolioState.RETIRED for p in mission.programs),sum(p.estimated_allocation for p in active),len(domains),mean(scores) if scores else None)
    def _require(self,mission,program_id):
        try:return mission.program_map()[program_id]
        except KeyError as e: raise KeyError(f'unknown program: {program_id}') from e
    @staticmethod
    def _replace(programs,updated): return tuple(sorted((updated if p.program_id==updated.program_id else p for p in programs),key=lambda p:p.program_id))
    def _event(self,mission,kind,subject_id,detail):
        parent=mission.events[-1].event_sha256 if mission.events else None
        event=ScientificMissionEvent.build(sequence=len(mission.events)+1,kind=kind,subject_id=subject_id,detail=detail,parent_event_sha256=parent)
        return self._seal(replace(mission,events=(*mission.events,event)))
    @staticmethod
    def _seal(mission):
        payload={'mission_id':mission.mission_id,'program_memory_sha256':mission.program_memory_sha256,'state':mission.state.value,'programs':[{'program_id':p.program_id,'objective':p.objective,'state':p.state.value,'strategic_value':p.strategic_value,'diversity_value':p.diversity_value,'memory_support':p.memory_support,'coordination_value':p.coordination_value,'estimated_allocation':p.estimated_allocation,'portfolio_score':p.portfolio_score,'domains':list(p.domains),'complementary_program_ids':list(p.complementary_program_ids),'metadata':list(p.metadata)} for p in mission.programs],'events':[e.event_sha256 for e in mission.events]}
        return replace(mission,mission_sha256=sha256(json.dumps(payload,sort_keys=True,separators=(',',':')).encode()).hexdigest())
