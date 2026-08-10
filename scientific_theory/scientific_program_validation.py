from .scientific_program_contracts import ScientificProgramRecord

def validate_scientific_program_record(program: ScientificProgramRecord) -> None:
    ids = [p.priority_id for p in program.priorities]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate priority_id in scientific program.")
    for p in program.priorities:
        if set(p.preferred_tags) & set(p.avoid_tags):
            raise ValueError("preferred and avoid tags overlap.")
    previous = None
    hashes = set()
    for index, event in enumerate(program.events, start=1):
        if event.sequence != index:
            raise ValueError("scientific program event sequence is not contiguous.")
        if event.parent_event_sha256 != previous:
            raise ValueError("scientific program event hash-chain is broken.")
        if event.event_sha256 in hashes:
            raise ValueError("duplicate scientific program event hash.")
        hashes.add(event.event_sha256)
        previous = event.event_sha256

def validate_n12_public_api(module: object) -> None:
    required = (
        "ResearchPriorityState", "ScientificProgramState", "ScientificProgramEventKind",
        "ScientificProgramPolicy", "ResearchPriority", "ScientificProgramEvent",
        "ScientificProgramRecord", "ScientificProgramMetrics", "PriorityAdaptationResult",
        "ScientificProgramEngine", "validate_scientific_program_record", "validate_n12_public_api",
    )
    missing = [name for name in required if not hasattr(module, name)]
    if missing:
        raise AttributeError("N12 public API missing: " + ", ".join(missing))
