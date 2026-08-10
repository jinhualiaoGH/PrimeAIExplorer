from .institutional_strategy_contracts import InstitutionalStrategyRecord

def validate_institutional_strategy_record(strategy: InstitutionalStrategyRecord)->None:
    ids=[o.objective_id for o in strategy.objectives]
    if len(ids)!=len(set(ids)): raise ValueError("duplicate objective_id in institutional strategy.")
    pids=[p.proposal_id for p in strategy.proposals]
    if len(pids)!=len(set(pids)): raise ValueError("duplicate proposal_id in institutional strategy.")
    known=set(ids)
    for o in strategy.objectives:
        if set(o.preferred_domains)&set(o.avoid_domains): raise ValueError("preferred_domains and avoid_domains overlap.")
    for p in strategy.proposals:
        if not set(p.target_objective_ids).issubset(known): raise ValueError("proposal references unknown target objective.")
    previous=None; hashes=set()
    for i,e in enumerate(strategy.events,start=1):
        if e.sequence!=i: raise ValueError("institutional strategy event sequence is not contiguous.")
        if e.parent_event_sha256!=previous: raise ValueError("institutional strategy event hash-chain is broken.")
        if e.event_sha256 in hashes: raise ValueError("duplicate institutional strategy event hash.")
        hashes.add(e.event_sha256); previous=e.event_sha256

def validate_n15_public_api(module:object)->None:
    required=("InstitutionalStrategyState","StrategicObjectiveState","InstitutionalAdaptationKind","InstitutionalStrategyEventKind","InstitutionalStrategyPolicy","StrategicObjective","InstitutionalAdaptationProposal","InstitutionalStrategyEvent","InstitutionalStrategyRecord","InstitutionalStrategyMetrics","InstitutionalObjectiveAdaptationResult","InstitutionalStrategyEngine","validate_institutional_strategy_record","validate_n15_public_api")
    missing=[name for name in required if not hasattr(module,name)]
    if missing: raise AttributeError("N15 public API missing: "+", ".join(missing))
