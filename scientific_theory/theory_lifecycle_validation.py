from kernel.exceptions import ValidationError
from .theory_lifecycle_contracts import TheoryLifecycleRecord, TheoryLifecycleState

def validate_theory_lifecycle_record(record):
    if not isinstance(record,TheoryLifecycleRecord):
        raise ValidationError("record must be TheoryLifecycleRecord.")
    if record.events[0].from_state is not TheoryLifecycleState.FORMED or record.events[0].to_state is not TheoryLifecycleState.FORMED:
        raise ValidationError("first lifecycle event must establish FORMED state.")

def validate_n6_public_api(module):
    required=(
        "TheoryLifecycleEngine","TheoryLifecycleEvent","TheoryLifecycleEventKind",
        "TheoryLifecyclePolicy","TheoryLifecycleRecord","TheoryLifecycleResult",
        "TheoryLifecycleState","TheoryLifecycleTransition",
        "validate_n6_public_api","validate_theory_lifecycle_record",
    )
    exported=set(getattr(module,"__all__",()))
    for name in required:
        if not hasattr(module,name):
            raise ValidationError(f"scientific_theory public API missing {name}.")
        if name not in exported:
            raise ValidationError(f"scientific_theory __all__ missing {name}.")
