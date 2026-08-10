from __future__ import annotations
import hashlib
from kernel.exceptions import ValidationError
from .theory_lifecycle_contracts import (
    TheoryLifecycleEvent, TheoryLifecycleEventKind, TheoryLifecyclePolicy,
    TheoryLifecycleRecord, TheoryLifecycleResult, TheoryLifecycleState,
    TheoryLifecycleTransition,
)

_ALLOWED = {
    TheoryLifecycleState.FORMED:{
        TheoryLifecycleState.COMPETING:TheoryLifecycleEventKind.ENTER_COMPETITION},
    TheoryLifecycleState.COMPETING:{
        TheoryLifecycleState.LEADING:TheoryLifecycleEventKind.BECOME_LEADING,
        TheoryLifecycleState.CHALLENGED:TheoryLifecycleEventKind.CHALLENGE,
        TheoryLifecycleState.REJECTED:TheoryLifecycleEventKind.REJECT,
        TheoryLifecycleState.DORMANT:TheoryLifecycleEventKind.DORMANCY},
    TheoryLifecycleState.LEADING:{
        TheoryLifecycleState.CHALLENGED:TheoryLifecycleEventKind.CHALLENGE,
        TheoryLifecycleState.SUPERSEDED:TheoryLifecycleEventKind.SUPERSEDE,
        TheoryLifecycleState.DORMANT:TheoryLifecycleEventKind.DORMANCY},
    TheoryLifecycleState.CHALLENGED:{
        TheoryLifecycleState.REFINING:TheoryLifecycleEventKind.BEGIN_REFINEMENT,
        TheoryLifecycleState.REJECTED:TheoryLifecycleEventKind.REJECT,
        TheoryLifecycleState.DORMANT:TheoryLifecycleEventKind.DORMANCY},
    TheoryLifecycleState.REFINING:{
        TheoryLifecycleState.REVISED:TheoryLifecycleEventKind.COMPLETE_REVISION,
        TheoryLifecycleState.REJECTED:TheoryLifecycleEventKind.REJECT},
    TheoryLifecycleState.REVISED:{
        TheoryLifecycleState.RECOMPETING:TheoryLifecycleEventKind.REENTER_COMPETITION,
        TheoryLifecycleState.SUPERSEDED:TheoryLifecycleEventKind.SUPERSEDE},
    TheoryLifecycleState.RECOMPETING:{
        TheoryLifecycleState.LEADING:TheoryLifecycleEventKind.BECOME_LEADING,
        TheoryLifecycleState.CHALLENGED:TheoryLifecycleEventKind.CHALLENGE,
        TheoryLifecycleState.REJECTED:TheoryLifecycleEventKind.REJECT,
        TheoryLifecycleState.DORMANT:TheoryLifecycleEventKind.DORMANCY},
    TheoryLifecycleState.DORMANT:{
        TheoryLifecycleState.REACTIVATED:TheoryLifecycleEventKind.REACTIVATE},
    TheoryLifecycleState.REACTIVATED:{
        TheoryLifecycleState.COMPETING:TheoryLifecycleEventKind.ENTER_COMPETITION},
    TheoryLifecycleState.REJECTED:{},
    TheoryLifecycleState.SUPERSEDED:{},
}

class TheoryLifecycleEngine:
    def start(self,*,theory_id,reason="theory formed",generation=1,predecessor_theory_id=None):
        theory_id=theory_id.strip()
        if not theory_id:
            raise ValidationError("theory_id must be non-empty.")
        event=TheoryLifecycleEvent(
            self._event_id(theory_id,1,TheoryLifecycleEventKind.FORMATION,TheoryLifecycleState.FORMED),
            theory_id,TheoryLifecycleEventKind.FORMATION,
            TheoryLifecycleState.FORMED,TheoryLifecycleState.FORMED,
            reason,1,None,
        )
        return TheoryLifecycleRecord(
            theory_id,TheoryLifecycleState.FORMED,(event,),generation,
            predecessor_theory_id,None,
        )

    def transition(self,*,record,to_state,reason,policy=None):
        if not isinstance(record,TheoryLifecycleRecord):
            raise ValidationError("record must be TheoryLifecycleRecord.")
        if not isinstance(to_state,TheoryLifecycleState):
            raise ValidationError("to_state must be TheoryLifecycleState.")
        policy=TheoryLifecyclePolicy() if policy is None else policy
        if not isinstance(policy,TheoryLifecyclePolicy):
            raise ValidationError("policy must be TheoryLifecyclePolicy.")
        allowed=_ALLOWED[record.current_state]
        if to_state not in allowed:
            raise ValidationError(
                f"illegal theory lifecycle transition: "
                f"{record.current_state.value} -> {to_state.value}."
            )
        if record.current_state is TheoryLifecycleState.DORMANT and to_state is TheoryLifecycleState.REACTIVATED and not policy.allow_reactivation:
            raise ValidationError("policy does not allow theory reactivation.")
        if record.current_state is TheoryLifecycleState.REVISED and to_state is TheoryLifecycleState.RECOMPETING and not policy.allow_recompeting_after_revision:
            raise ValidationError("policy does not allow recompeting after revision.")
        kind=allowed[to_state]
        transition=TheoryLifecycleTransition(
            record.theory_id,record.current_state,to_state,kind,reason)
        sequence=len(record.events)+1
        event=TheoryLifecycleEvent(
            self._event_id(record.theory_id,sequence,kind,to_state),
            record.theory_id,kind,record.current_state,to_state,reason,
            sequence,record.events[-1].event_sha256,
        )
        new_record=TheoryLifecycleRecord(
            record.theory_id,to_state,record.events+(event,),record.generation,
            record.predecessor_theory_id,record.successor_theory_id,
        )
        return TheoryLifecycleResult(new_record,transition,policy.policy_sha256)

    def revise_to_successor(self,*,parent_record,successor_theory_id,reason):
        if parent_record.current_state is not TheoryLifecycleState.REVISED:
            raise ValidationError("successor theory can only be created from a REVISED lifecycle record.")
        successor_theory_id=successor_theory_id.strip()
        if not successor_theory_id:
            raise ValidationError("successor_theory_id must be non-empty.")
        if successor_theory_id == parent_record.theory_id:
            raise ValidationError("successor theory must have a distinct identity.")
        parent=TheoryLifecycleRecord(
            parent_record.theory_id,parent_record.current_state,
            parent_record.events,parent_record.generation,
            parent_record.predecessor_theory_id,successor_theory_id,
        )
        successor=self.start(
            theory_id=successor_theory_id,
            reason=reason,
            generation=parent_record.generation+1,
            predecessor_theory_id=parent_record.theory_id,
        )
        return parent,successor

    @staticmethod
    def _event_id(theory_id,sequence,kind,to_state):
        digest=hashlib.sha256(
            f"{theory_id}|{sequence}|{kind.value}|{to_state.value}".encode()
        ).hexdigest()[:20].upper()
        return f"N6-EVENT-{digest}"
