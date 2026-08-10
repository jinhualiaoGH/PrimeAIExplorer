from __future__ import annotations
from dataclasses import dataclass
from enum import Enum
import hashlib
from kernel.exceptions import ValidationError

def _text(name, value):
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"{name} must be a non-empty string.")
    return value.strip()

def _sha(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()

class TheoryLifecycleState(str, Enum):
    FORMED="formed"
    COMPETING="competing"
    LEADING="leading"
    CHALLENGED="challenged"
    REFINING="refining"
    REVISED="revised"
    RECOMPETING="recompeting"
    SUPERSEDED="superseded"
    REJECTED="rejected"
    DORMANT="dormant"
    REACTIVATED="reactivated"

class TheoryLifecycleEventKind(str, Enum):
    FORMATION="formation"
    ENTER_COMPETITION="enter_competition"
    BECOME_LEADING="become_leading"
    CHALLENGE="challenge"
    BEGIN_REFINEMENT="begin_refinement"
    COMPLETE_REVISION="complete_revision"
    REENTER_COMPETITION="reenter_competition"
    SUPERSEDE="supersede"
    REJECT="reject"
    DORMANCY="dormancy"
    REACTIVATE="reactivate"

@dataclass(frozen=True)
class TheoryLifecyclePolicy:
    allow_reactivation: bool = True
    allow_recompeting_after_revision: bool = True

    @property
    def policy_sha256(self):
        return _sha(
            f"{self.allow_reactivation}|"
            f"{self.allow_recompeting_after_revision}"
        )

@dataclass(frozen=True)
class TheoryLifecycleEvent:
    event_id: str
    theory_id: str
    kind: TheoryLifecycleEventKind
    from_state: TheoryLifecycleState
    to_state: TheoryLifecycleState
    reason: str
    sequence_number: int
    parent_event_sha256: str | None = None

    def __post_init__(self):
        object.__setattr__(self,"event_id",_text("event_id",self.event_id))
        object.__setattr__(self,"theory_id",_text("theory_id",self.theory_id))
        object.__setattr__(self,"reason",_text("reason",self.reason))
        if not isinstance(self.kind, TheoryLifecycleEventKind):
            raise ValidationError("kind must be TheoryLifecycleEventKind.")
        if not isinstance(self.from_state, TheoryLifecycleState):
            raise ValidationError("from_state must be TheoryLifecycleState.")
        if not isinstance(self.to_state, TheoryLifecycleState):
            raise ValidationError("to_state must be TheoryLifecycleState.")
        if isinstance(self.sequence_number,bool) or not isinstance(self.sequence_number,int) or self.sequence_number < 1:
            raise ValidationError("sequence_number must be an integer >= 1.")
        if self.parent_event_sha256 is not None:
            value = self.parent_event_sha256.lower()
            if len(value) != 64 or any(c not in "0123456789abcdef" for c in value):
                raise ValidationError("parent_event_sha256 must be a SHA-256 digest.")
            object.__setattr__(self,"parent_event_sha256",value)

    @property
    def event_sha256(self):
        return _sha("|".join((
            self.theory_id,self.kind.value,self.from_state.value,
            self.to_state.value,self.reason,str(self.sequence_number),
            self.parent_event_sha256 or "",
        )))

@dataclass(frozen=True)
class TheoryLifecycleRecord:
    theory_id: str
    current_state: TheoryLifecycleState
    events: tuple[TheoryLifecycleEvent, ...]
    generation: int = 1
    predecessor_theory_id: str | None = None
    successor_theory_id: str | None = None

    def __post_init__(self):
        object.__setattr__(self,"theory_id",_text("theory_id",self.theory_id))
        if not isinstance(self.current_state, TheoryLifecycleState):
            raise ValidationError("current_state must be TheoryLifecycleState.")
        if isinstance(self.generation,bool) or not isinstance(self.generation,int) or self.generation < 1:
            raise ValidationError("generation must be an integer >= 1.")
        if not self.events:
            raise ValidationError("lifecycle record requires events.")
        ids=[x.event_id for x in self.events]
        if len(ids)!=len(set(ids)):
            raise ValidationError("duplicate lifecycle event id.")
        if [x.sequence_number for x in self.events] != list(range(1,len(self.events)+1)):
            raise ValidationError("lifecycle event sequence must be contiguous from 1.")
        if any(x.theory_id != self.theory_id for x in self.events):
            raise ValidationError("all lifecycle events must reference record theory_id.")
        if self.events[-1].to_state is not self.current_state:
            raise ValidationError("current_state must match final lifecycle event.")
        for i in range(1,len(self.events)):
            prev=self.events[i-1]; cur=self.events[i]
            if cur.from_state is not prev.to_state:
                raise ValidationError("lifecycle event states must form a continuous chain.")
            if cur.parent_event_sha256 != prev.event_sha256:
                raise ValidationError("lifecycle event parent hash chain is invalid.")

    @property
    def lifecycle_sha256(self):
        return _sha("|".join((
            self.theory_id,self.current_state.value,str(self.generation),
            self.predecessor_theory_id or "",self.successor_theory_id or "",
            *(x.event_sha256 for x in self.events),
        )))

@dataclass(frozen=True)
class TheoryLifecycleTransition:
    theory_id: str
    from_state: TheoryLifecycleState
    to_state: TheoryLifecycleState
    kind: TheoryLifecycleEventKind
    reason: str

@dataclass(frozen=True)
class TheoryLifecycleResult:
    record: TheoryLifecycleRecord
    transition: TheoryLifecycleTransition
    policy_sha256: str

    @property
    def result_sha256(self):
        return _sha("|".join((
            self.record.lifecycle_sha256,
            self.transition.theory_id,
            self.transition.from_state.value,
            self.transition.to_state.value,
            self.transition.kind.value,
            self.transition.reason,
            self.policy_sha256,
        )))
