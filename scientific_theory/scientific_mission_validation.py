from .scientific_mission_contracts import *
def validate_scientific_mission_record(mission):
    ids=[p.program_id for p in mission.programs]
    if len(ids)!=len(set(ids)): raise ValueError('duplicate program_id in scientific mission.')
    known=set(ids)
    for p in mission.programs:
        if p.program_id in p.complementary_program_ids: raise ValueError('program cannot complement itself.')
        if not set(p.complementary_program_ids).issubset(known): raise ValueError('unknown complementary program reference.')
    prev=None; hashes=set()
    for i,e in enumerate(mission.events,start=1):
        if e.sequence!=i: raise ValueError('scientific mission event sequence is not contiguous.')
        if e.parent_event_sha256!=prev: raise ValueError('scientific mission event hash-chain is broken.')
        if e.event_sha256 in hashes: raise ValueError('duplicate scientific mission event hash.')
        hashes.add(e.event_sha256); prev=e.event_sha256

def validate_n13_public_api(module):
    required=('ProgramPortfolioState','ScientificMissionState','ScientificMissionEventKind','ScientificMissionPolicy','ScientificProgramPortfolioEntry','ScientificMissionEvent','ScientificMissionRecord','ScientificMissionMetrics','MissionPortfolioAdaptationResult','ScientificMissionEngine','validate_scientific_mission_record','validate_n13_public_api')
    missing=[n for n in required if not hasattr(module,n)]
    if missing: raise AttributeError('N13 public API missing: '+', '.join(missing))
