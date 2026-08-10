from __future__ import annotations
from dataclasses import replace
from hashlib import sha256
import json
from statistics import mean
from .institutional_strategy_contracts import *

class InstitutionalStrategyEngine:
    def register(self,*,strategy_id,institution_sha256,objectives,reason="institutional strategy registered"):
        if not strategy_id.strip(): raise ValueError("strategy_id must be non-empty.")
        if not institution_sha256.strip(): raise ValueError("institution_sha256 must be non-empty.")
        if not objectives: raise ValueError("institutional strategy must contain at least one objective.")
        ordered=tuple(sorted(objectives,key=lambda x:x.objective_id))
        ids=[x.objective_id for x in ordered]
        if len(ids)!=len(set(ids)): raise ValueError("duplicate objective_id in institutional strategy.")
        return self._append(InstitutionalStrategyRecord(strategy_id,institution_sha256,InstitutionalStrategyState.DRAFT,ordered),InstitutionalStrategyEventKind.REGISTERED,strategy_id,reason)

    def activate(self,*,strategy,reason="institutional strategy activated"):
        if strategy.state is not InstitutionalStrategyState.DRAFT: raise ValueError("only draft strategy can activate.")
        return self._append(replace(strategy,state=InstitutionalStrategyState.ACTIVE),InstitutionalStrategyEventKind.ACTIVATED,strategy.strategy_id,reason)

    def pause(self,*,strategy,policy=None,reason="institutional strategy paused"):
        policy=policy or InstitutionalStrategyPolicy()
        if not policy.allow_pause_resume: raise ValueError("policy does not allow pause/resume.")
        if strategy.state is not InstitutionalStrategyState.ACTIVE: raise ValueError("only active strategy can pause.")
        return self._append(replace(strategy,state=InstitutionalStrategyState.PAUSED),InstitutionalStrategyEventKind.PAUSED,strategy.strategy_id,reason)

    def resume(self,*,strategy,policy=None,reason="institutional strategy resumed"):
        policy=policy or InstitutionalStrategyPolicy()
        if not policy.allow_pause_resume: raise ValueError("policy does not allow pause/resume.")
        if strategy.state is not InstitutionalStrategyState.PAUSED: raise ValueError("only paused strategy can resume.")
        return self._append(replace(strategy,state=InstitutionalStrategyState.ACTIVE),InstitutionalStrategyEventKind.RESUMED,strategy.strategy_id,reason)

    @staticmethod
    def calculate_objective_score(*,evidence_support,institutional_alignment,novelty_value,resilience_value,coordination_value,estimated_allocation,policy=None):
        policy=policy or InstitutionalStrategyPolicy()
        return (policy.evidence_weight*float(evidence_support)+policy.institutional_alignment_weight*float(institutional_alignment)+policy.novelty_weight*float(novelty_value)+policy.resilience_weight*float(resilience_value)+policy.coordination_weight*float(coordination_value)-policy.cost_weight*float(estimated_allocation))

    def adapt_objectives(self,*,strategy,policy=None,reason="institutional strategic objectives adapted"):
        policy=policy or InstitutionalStrategyPolicy()
        if strategy.state not in {InstitutionalStrategyState.DRAFT,InstitutionalStrategyState.ACTIVE,InstitutionalStrategyState.ADAPTING,InstitutionalStrategyState.PAUSED}: raise ValueError("strategy state does not allow objective adaptation.")
        scored=[]
        for o in strategy.objectives:
            if o.state in {StrategicObjectiveState.RETIRED,StrategicObjectiveState.COMPLETED}: scored.append(o); continue
            score=self.calculate_objective_score(evidence_support=o.evidence_support,institutional_alignment=o.institutional_alignment,novelty_value=o.novelty_value,resilience_value=o.resilience_value,coordination_value=o.coordination_value,estimated_allocation=o.estimated_allocation,policy=policy)
            scored.append(replace(o,objective_score=score))
        eligible=[o for o in scored if o.state not in {StrategicObjectiveState.RETIRED,StrategicObjectiveState.COMPLETED}]
        ranked=sorted(eligible,key=lambda o:(-float(o.objective_score),o.objective_id))
        selected=[]; allocation=0.0
        for o in ranked:
            if policy.maximum_active_objectives is not None and len(selected)>=policy.maximum_active_objectives: break
            candidate=allocation+o.estimated_allocation
            if policy.maximum_total_allocation is not None and candidate>policy.maximum_total_allocation: continue
            selected.append(o.objective_id); allocation=candidate
        if len(selected)<policy.minimum_active_objectives: raise ValueError("objective adaptation cannot satisfy minimum_active_objectives.")
        ss=set(selected); deferred=[]; updated=[]
        for o in scored:
            if o.state in {StrategicObjectiveState.RETIRED,StrategicObjectiveState.COMPLETED}: updated.append(o)
            elif o.objective_id in ss: updated.append(replace(o,state=StrategicObjectiveState.ACTIVE))
            else: updated.append(replace(o,state=StrategicObjectiveState.DEFERRED)); deferred.append(o.objective_id)
        s=replace(strategy,objectives=tuple(sorted(updated,key=lambda o:o.objective_id)))
        s=self._append(s,InstitutionalStrategyEventKind.OBJECTIVES_ADAPTED,strategy.strategy_id,f"{reason}; active={','.join(sorted(selected))}; allocation={allocation!r}")
        return InstitutionalObjectiveAdaptationResult(s,tuple(sorted(selected)),tuple(sorted(deferred)),self.metrics(s))

    def propose_adaptation(self,*,strategy,proposal_id,kind,rationale,supporting_mission_ids,target_objective_ids=(),proposed_allocation_delta=0.0,policy=None):
        policy=policy or InstitutionalStrategyPolicy()
        if strategy.state not in {InstitutionalStrategyState.ACTIVE,InstitutionalStrategyState.ADAPTING,InstitutionalStrategyState.PAUSED}: raise ValueError("strategy state does not allow adaptation proposals.")
        if proposal_id in strategy.proposal_map(): raise ValueError("duplicate proposal_id.")
        if kind is not InstitutionalAdaptationKind.CONTINUE and len(supporting_mission_ids)<policy.minimum_supporting_missions_for_change: raise ValueError("strategic change lacks minimum supporting missions.")
        unknown=set(target_objective_ids)-set(strategy.objective_map())
        if unknown: raise ValueError("unknown target objective(s): "+", ".join(sorted(unknown)))
        p=InstitutionalAdaptationProposal.build(proposal_id=proposal_id,kind=kind,rationale=rationale,supporting_mission_ids=tuple(sorted(supporting_mission_ids)),target_objective_ids=tuple(sorted(target_objective_ids)),proposed_allocation_delta=proposed_allocation_delta)
        s=replace(strategy,state=InstitutionalStrategyState.ADAPTING,proposals=tuple(sorted((*strategy.proposals,p),key=lambda x:x.proposal_id)))
        return self._append(s,InstitutionalStrategyEventKind.ADAPTATION_PROPOSED,proposal_id,f"{kind.value}: {rationale}; support={','.join(p.supporting_mission_ids)}")

    def apply_adaptation(self,*,strategy,proposal_id,reason="institutional adaptation applied"):
        try: p=strategy.proposal_map()[proposal_id]
        except KeyError as exc: raise KeyError(f"unknown proposal: {proposal_id}") from exc
        if strategy.state is not InstitutionalStrategyState.ADAPTING: raise ValueError("only adapting strategy can apply an adaptation proposal.")
        state=InstitutionalStrategyState.PAUSED if p.kind is InstitutionalAdaptationKind.PAUSE else InstitutionalStrategyState.RETIRED if p.kind is InstitutionalAdaptationKind.RETIRE else InstitutionalStrategyState.ACTIVE
        return self._append(replace(strategy,state=state),InstitutionalStrategyEventKind.ADAPTATION_APPLIED,proposal_id,f"{p.kind.value}: {reason}")

    def change_objective_state(self,*,strategy,objective_id,to_state,reason,policy=None):
        policy=policy or InstitutionalStrategyPolicy()
        try: o=strategy.objective_map()[objective_id]
        except KeyError as exc: raise KeyError(f"unknown objective: {objective_id}") from exc
        if o.state is StrategicObjectiveState.RETIRED and to_state is not StrategicObjectiveState.RETIRED: raise ValueError("retired strategic objective is terminal.")
        if o.state is StrategicObjectiveState.COMPLETED and to_state is not StrategicObjectiveState.COMPLETED: raise ValueError("completed strategic objective is terminal.")
        candidate=replace(strategy,objectives=tuple(sorted((replace(o,state=to_state) if x.objective_id==objective_id else x for x in strategy.objectives),key=lambda x:x.objective_id)))
        active=sum(x.state is StrategicObjectiveState.ACTIVE for x in candidate.objectives)
        if strategy.state is InstitutionalStrategyState.ACTIVE and active<policy.minimum_active_objectives: raise ValueError("operation would violate minimum_active_objectives.")
        return self._append(candidate,InstitutionalStrategyEventKind.OBJECTIVES_ADAPTED,objective_id,f"{o.state.value}->{to_state.value}: {reason}")

    def supersede(self,*,strategy,reason):
        if strategy.state in {InstitutionalStrategyState.SUPERSEDED,InstitutionalStrategyState.RETIRED}: raise ValueError("superseded/retired strategy cannot be superseded.")
        return self._append(replace(strategy,state=InstitutionalStrategyState.SUPERSEDED),InstitutionalStrategyEventKind.SUPERSEDED,strategy.strategy_id,reason)

    def retire(self,*,strategy,reason):
        if strategy.state is InstitutionalStrategyState.RETIRED: raise ValueError("strategy is already retired.")
        return self._append(replace(strategy,state=InstitutionalStrategyState.RETIRED),InstitutionalStrategyEventKind.RETIRED,strategy.strategy_id,reason)

    def metrics(self,strategy):
        active=[o for o in strategy.objectives if o.state is StrategicObjectiveState.ACTIVE]
        scores=[float(o.objective_score) for o in active if o.objective_score is not None]
        domains={d for o in active for d in o.preferred_domains}
        return InstitutionalStrategyMetrics(len(strategy.objectives),len(active),sum(o.state is StrategicObjectiveState.DEFERRED for o in strategy.objectives),sum(o.state is StrategicObjectiveState.COMPLETED for o in strategy.objectives),sum(o.state is StrategicObjectiveState.RETIRED for o in strategy.objectives),sum(o.estimated_allocation for o in active),len(domains),mean(scores) if scores else None,len(strategy.proposals))

    def _append(self,strategy,kind,subject_id,detail):
        parent=strategy.events[-1].event_sha256 if strategy.events else None
        event=InstitutionalStrategyEvent.build(sequence=len(strategy.events)+1,kind=kind,subject_id=subject_id,detail=detail,parent_event_sha256=parent)
        return self._seal(replace(strategy,events=(*strategy.events,event)))

    @staticmethod
    def _seal(strategy):
        payload={"strategy_id":strategy.strategy_id,"institution_sha256":strategy.institution_sha256,"state":strategy.state.value,
        "objectives":[{"objective_id":o.objective_id,"description":o.description,"state":o.state.value,"evidence_support":o.evidence_support,"institutional_alignment":o.institutional_alignment,"novelty_value":o.novelty_value,"resilience_value":o.resilience_value,"coordination_value":o.coordination_value,"estimated_allocation":o.estimated_allocation,"objective_score":o.objective_score,"supporting_mission_ids":list(o.supporting_mission_ids),"preferred_domains":list(o.preferred_domains),"avoid_domains":list(o.avoid_domains),"metadata":list(o.metadata)} for o in strategy.objectives],
        "proposals":[p.proposal_sha256 for p in strategy.proposals],"events":[e.event_sha256 for e in strategy.events]}
        return replace(strategy,strategy_sha256=sha256(json.dumps(payload,sort_keys=True,separators=(",",":")).encode()).hexdigest())
