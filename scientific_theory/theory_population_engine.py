from __future__ import annotations

from dataclasses import replace
from hashlib import sha256
import json
from statistics import mean
from typing import Iterable

from .theory_population_contracts import (
    TheoryPortfolioEvent,
    TheoryPortfolioEventKind,
    TheoryPortfolioMember,
    TheoryPortfolioMetrics,
    TheoryPortfolioPolicy,
    TheoryPortfolioSelectionResult,
    TheoryPortfolioSnapshot,
    TheoryPopulationState,
)


_TERMINAL_STATES = {
    TheoryPopulationState.SUPERSEDED,
    TheoryPopulationState.REJECTED,
}


class TheoryPortfolioEngine:
    """Govern a population of competing scientific theories without asserting truth."""

    def empty(self) -> TheoryPortfolioSnapshot:
        return self._seal(TheoryPortfolioSnapshot())

    def register(
        self,
        *,
        portfolio: TheoryPortfolioSnapshot,
        theory_id: str,
        generation: int = 1,
        family_id: str | None = None,
        predecessor_theory_id: str | None = None,
        metadata: dict[str, str] | None = None,
        reason: str = "registered in theory portfolio",
    ) -> TheoryPortfolioSnapshot:
        members = portfolio.member_map()
        if theory_id in members:
            raise ValueError(f"theory already registered: {theory_id}")

        member = TheoryPortfolioMember(
            theory_id=theory_id,
            generation=generation,
            family_id=family_id,
            predecessor_theory_id=predecessor_theory_id,
            metadata=tuple(sorted((metadata or {}).items())),
        )

        updated = tuple(sorted((*portfolio.members, member), key=lambda m: m.theory_id))
        return self._append_event(
            TheoryPortfolioSnapshot(members=updated, events=portfolio.events),
            kind=TheoryPortfolioEventKind.REGISTERED,
            theory_id=theory_id,
            detail=reason,
        )

    def score(
        self,
        *,
        portfolio: TheoryPortfolioSnapshot,
        theory_id: str,
        score: float,
        reason: str = "portfolio evidence score updated",
    ) -> TheoryPortfolioSnapshot:
        if not isinstance(score, (int, float)):
            raise TypeError("score must be numeric.")
        member = self._require_member(portfolio, theory_id)
        if member.state in _TERMINAL_STATES:
            raise ValueError("terminal theories cannot be rescored.")

        updated_member = replace(member, score=float(score))
        updated = self._replace_member(portfolio.members, updated_member)
        return self._append_event(
            TheoryPortfolioSnapshot(members=updated, events=portfolio.events),
            kind=TheoryPortfolioEventKind.SCORED,
            theory_id=theory_id,
            detail=f"{reason}; score={float(score)!r}",
        )

    def change_state(
        self,
        *,
        portfolio: TheoryPortfolioSnapshot,
        theory_id: str,
        to_state: TheoryPopulationState,
        reason: str,
        policy: TheoryPortfolioPolicy | None = None,
    ) -> TheoryPortfolioSnapshot:
        policy = policy or TheoryPortfolioPolicy()
        member = self._require_member(portfolio, theory_id)

        if member.state is TheoryPopulationState.REJECTED:
            if to_state is TheoryPopulationState.ACTIVE and policy.allow_rejected_reactivation:
                pass
            elif to_state is not TheoryPopulationState.REJECTED:
                raise ValueError("rejected theory is terminal under current policy.")

        if member.state is TheoryPopulationState.DORMANT:
            if to_state is TheoryPopulationState.ACTIVE and not policy.allow_reactivation:
                raise ValueError("policy does not allow dormant theory reactivation.")

        updated_member = replace(member, state=to_state)
        updated = self._replace_member(portfolio.members, updated_member)

        candidate = TheoryPortfolioSnapshot(members=updated, events=portfolio.events)
        self._enforce_population_floor(candidate, policy)

        return self._append_event(
            candidate,
            kind=TheoryPortfolioEventKind.STATE_CHANGED,
            theory_id=theory_id,
            detail=f"{member.state.value}->{to_state.value}: {reason}",
        )

    def link_successor(
        self,
        *,
        portfolio: TheoryPortfolioSnapshot,
        predecessor_theory_id: str,
        successor_theory_id: str,
        reason: str = "successor lineage linked",
    ) -> TheoryPortfolioSnapshot:
        predecessor = self._require_member(portfolio, predecessor_theory_id)
        successor = self._require_member(portfolio, successor_theory_id)

        if predecessor.successor_theory_id not in (None, successor_theory_id):
            raise ValueError("predecessor already has a different successor.")
        if successor.predecessor_theory_id not in (None, predecessor_theory_id):
            raise ValueError("successor already has a different predecessor.")
        if successor.generation <= predecessor.generation:
            raise ValueError("successor generation must exceed predecessor generation.")

        p2 = replace(predecessor, successor_theory_id=successor_theory_id)
        s2 = replace(successor, predecessor_theory_id=predecessor_theory_id)
        members = self._replace_member(portfolio.members, p2)
        members = self._replace_member(members, s2)

        return self._append_event(
            TheoryPortfolioSnapshot(members=members, events=portfolio.events),
            kind=TheoryPortfolioEventKind.SUCCESSOR_LINKED,
            theory_id=successor_theory_id,
            detail=f"{predecessor_theory_id}->{successor_theory_id}: {reason}",
        )

    def apply_selection(
        self,
        *,
        portfolio: TheoryPortfolioSnapshot,
        retain_count: int,
        policy: TheoryPortfolioPolicy | None = None,
        reason: str = "portfolio selection pressure applied",
    ) -> TheoryPortfolioSelectionResult:
        policy = policy or TheoryPortfolioPolicy()

        if retain_count < policy.minimum_active_population:
            raise ValueError(
                "retain_count cannot be below policy.minimum_active_population."
            )
        if (
            policy.maximum_active_population is not None
            and retain_count > policy.maximum_active_population
        ):
            raise ValueError(
                "retain_count exceeds policy.maximum_active_population."
            )

        eligible = [
            m
            for m in portfolio.members
            if m.state not in _TERMINAL_STATES and m.score is not None
        ]
        if len(eligible) < retain_count:
            raise ValueError("not enough scored non-terminal theories for selection.")

        ranked = sorted(
            eligible,
            key=lambda m: (-float(m.score), m.theory_id),
        )
        retained_ids = {m.theory_id for m in ranked[:retain_count]}

        updated_members = []
        challenged = []
        dormant = []

        for member in portfolio.members:
            new_member = member

            if member in eligible:
                if member.theory_id in retained_ids:
                    new_member = replace(member, state=TheoryPopulationState.ACTIVE)
                else:
                    if policy.preserve_challengers:
                        new_member = replace(
                            member,
                            state=TheoryPopulationState.CHALLENGED,
                        )
                        challenged.append(member.theory_id)
                    else:
                        new_member = replace(
                            member,
                            state=TheoryPopulationState.DORMANT,
                        )
                        dormant.append(member.theory_id)

            updated_members.append(new_member)

        selected = TheoryPortfolioSnapshot(
            members=tuple(sorted(updated_members, key=lambda m: m.theory_id)),
            events=portfolio.events,
        )
        self._enforce_population_floor(selected, policy)

        selected = self._append_event(
            selected,
            kind=TheoryPortfolioEventKind.SELECTION_APPLIED,
            theory_id=None,
            detail=(
                f"{reason}; retain_count={retain_count}; "
                f"retained={','.join(sorted(retained_ids))}"
            ),
        )

        metrics = self.metrics(selected)

        return TheoryPortfolioSelectionResult(
            portfolio=selected,
            retained_theory_ids=tuple(sorted(retained_ids)),
            challenged_theory_ids=tuple(sorted(challenged)),
            dormant_theory_ids=tuple(sorted(dormant)),
            metrics=metrics,
        )

    def metrics(self, portfolio: TheoryPortfolioSnapshot) -> TheoryPortfolioMetrics:
        scored = [float(m.score) for m in portfolio.members if m.score is not None]
        families = {
            m.family_id
            for m in portfolio.members
            if m.family_id is not None
        }
        lineage_edges = sum(
            1 for m in portfolio.members if m.successor_theory_id is not None
        )

        return TheoryPortfolioMetrics(
            population_size=len(portfolio.members),
            active_population=sum(
                m.state is TheoryPopulationState.ACTIVE
                for m in portfolio.members
            ),
            challenged_population=sum(
                m.state is TheoryPopulationState.CHALLENGED
                for m in portfolio.members
            ),
            dormant_population=sum(
                m.state is TheoryPopulationState.DORMANT
                for m in portfolio.members
            ),
            terminal_population=sum(
                m.state in _TERMINAL_STATES
                for m in portfolio.members
            ),
            scored_population=len(scored),
            score_mean=mean(scored) if scored else None,
            score_spread=(max(scored) - min(scored)) if scored else None,
            family_count=len(families),
            lineage_edge_count=lineage_edges,
        )

    def _require_member(
        self,
        portfolio: TheoryPortfolioSnapshot,
        theory_id: str,
    ) -> TheoryPortfolioMember:
        try:
            return portfolio.member_map()[theory_id]
        except KeyError as exc:
            raise KeyError(f"unknown theory: {theory_id}") from exc

    @staticmethod
    def _replace_member(
        members: tuple[TheoryPortfolioMember, ...],
        updated: TheoryPortfolioMember,
    ) -> tuple[TheoryPortfolioMember, ...]:
        replaced = tuple(
            updated if m.theory_id == updated.theory_id else m
            for m in members
        )
        return tuple(sorted(replaced, key=lambda m: m.theory_id))

    @staticmethod
    def _enforce_population_floor(
        portfolio: TheoryPortfolioSnapshot,
        policy: TheoryPortfolioPolicy,
    ) -> None:
        active = sum(
            m.state is TheoryPopulationState.ACTIVE
            for m in portfolio.members
        )
        if active < policy.minimum_active_population:
            raise ValueError(
                "operation would violate minimum_active_population."
            )

    def _append_event(
        self,
        portfolio: TheoryPortfolioSnapshot,
        *,
        kind: TheoryPortfolioEventKind,
        theory_id: str | None,
        detail: str,
    ) -> TheoryPortfolioSnapshot:
        parent = (
            portfolio.events[-1].event_sha256
            if portfolio.events
            else None
        )
        event = TheoryPortfolioEvent.build(
            sequence=len(portfolio.events) + 1,
            kind=kind,
            theory_id=theory_id,
            detail=detail,
            parent_event_sha256=parent,
        )
        return self._seal(
            TheoryPortfolioSnapshot(
                members=portfolio.members,
                events=(*portfolio.events, event),
            )
        )

    @staticmethod
    def _seal(portfolio: TheoryPortfolioSnapshot) -> TheoryPortfolioSnapshot:
        payload = {
            "members": [
                {
                    "theory_id": m.theory_id,
                    "generation": m.generation,
                    "state": m.state.value,
                    "score": m.score,
                    "predecessor_theory_id": m.predecessor_theory_id,
                    "successor_theory_id": m.successor_theory_id,
                    "family_id": m.family_id,
                    "metadata": list(m.metadata),
                }
                for m in portfolio.members
            ],
            "events": [e.event_sha256 for e in portfolio.events],
        }
        digest = sha256(
            json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest()
        return replace(portfolio, portfolio_sha256=digest)
