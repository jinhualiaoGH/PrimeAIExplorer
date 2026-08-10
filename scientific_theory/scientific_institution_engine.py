from __future__ import annotations

from dataclasses import replace
from hashlib import sha256
import json
from statistics import mean

from .scientific_institution_contracts import (
    InstitutionPortfolioAdaptationResult,
    MissionPortfolioState,
    ScientificInstitutionEvent,
    ScientificInstitutionEventKind,
    ScientificInstitutionMetrics,
    ScientificInstitutionPolicy,
    ScientificInstitutionRecord,
    ScientificInstitutionState,
    ScientificMissionPortfolioEntry,
)


class ScientificInstitutionEngine:
    """
    Govern a portfolio of scientific missions at institution level.

    N14 performs mission-portfolio planning and allocation. It does not establish truth
    and does not execute missions directly.
    """

    def register(
        self,
        *,
        institution_id: str,
        mission_memory_sha256: str,
        missions: tuple[ScientificMissionPortfolioEntry, ...],
        reason: str = "scientific institution registered",
    ) -> ScientificInstitutionRecord:
        if not institution_id or not institution_id.strip():
            raise ValueError("institution_id must be non-empty.")
        if not mission_memory_sha256 or not mission_memory_sha256.strip():
            raise ValueError("mission_memory_sha256 must be non-empty.")
        if not missions:
            raise ValueError("scientific institution must contain at least one mission.")

        ordered = tuple(sorted(missions, key=lambda mission: mission.mission_id))
        ids = [mission.mission_id for mission in ordered]

        if len(ids) != len(set(ids)):
            raise ValueError("duplicate mission_id in scientific institution.")

        known = set(ids)
        for mission in ordered:
            unknown_complements = set(mission.complementary_mission_ids) - known
            unknown_conflicts = set(mission.conflicting_mission_ids) - known
            if unknown_complements:
                raise ValueError(
                    f"unknown complementary mission(s) for {mission.mission_id}: "
                    + ", ".join(sorted(unknown_complements))
                )
            if unknown_conflicts:
                raise ValueError(
                    f"unknown conflicting mission(s) for {mission.mission_id}: "
                    + ", ".join(sorted(unknown_conflicts))
                )

        record = ScientificInstitutionRecord(
            institution_id=institution_id,
            mission_memory_sha256=mission_memory_sha256,
            state=ScientificInstitutionState.PLANNED,
            missions=ordered,
        )

        return self._append_event(
            record,
            kind=ScientificInstitutionEventKind.REGISTERED,
            subject_id=institution_id,
            detail=reason,
        )

    def start(
        self,
        *,
        institution: ScientificInstitutionRecord,
        reason: str = "scientific institution started",
    ) -> ScientificInstitutionRecord:
        if institution.state is not ScientificInstitutionState.PLANNED:
            raise ValueError("only planned scientific institution can start.")

        return self._append_event(
            replace(institution, state=ScientificInstitutionState.ACTIVE),
            kind=ScientificInstitutionEventKind.STARTED,
            subject_id=institution.institution_id,
            detail=reason,
        )

    def pause(
        self,
        *,
        institution: ScientificInstitutionRecord,
        policy: ScientificInstitutionPolicy | None = None,
        reason: str = "scientific institution paused",
    ) -> ScientificInstitutionRecord:
        policy = policy or ScientificInstitutionPolicy()
        if not policy.allow_pause_resume:
            raise ValueError("policy does not allow pause/resume.")
        if institution.state is not ScientificInstitutionState.ACTIVE:
            raise ValueError("only active scientific institution can pause.")

        return self._append_event(
            replace(institution, state=ScientificInstitutionState.PAUSED),
            kind=ScientificInstitutionEventKind.PAUSED,
            subject_id=institution.institution_id,
            detail=reason,
        )

    def resume(
        self,
        *,
        institution: ScientificInstitutionRecord,
        policy: ScientificInstitutionPolicy | None = None,
        reason: str = "scientific institution resumed",
    ) -> ScientificInstitutionRecord:
        policy = policy or ScientificInstitutionPolicy()
        if not policy.allow_pause_resume:
            raise ValueError("policy does not allow pause/resume.")
        if institution.state is not ScientificInstitutionState.PAUSED:
            raise ValueError("only paused scientific institution can resume.")

        return self._append_event(
            replace(institution, state=ScientificInstitutionState.ACTIVE),
            kind=ScientificInstitutionEventKind.RESUMED,
            subject_id=institution.institution_id,
            detail=reason,
        )

    @staticmethod
    def calculate_portfolio_score(
        *,
        strategic_value: float,
        diversity_value: float,
        institutional_alignment: float,
        coordination_value: float,
        memory_support: float,
        estimated_allocation: float,
        policy: ScientificInstitutionPolicy | None = None,
    ) -> float:
        policy = policy or ScientificInstitutionPolicy()

        return (
            policy.strategic_value_weight * float(strategic_value)
            + policy.mission_diversity_weight * float(diversity_value)
            + policy.institutional_alignment_weight * float(institutional_alignment)
            + policy.coordination_value_weight * float(coordination_value)
            + policy.memory_support_weight * float(memory_support)
            - policy.cost_weight * float(estimated_allocation)
        )

    def adapt_portfolio(
        self,
        *,
        institution: ScientificInstitutionRecord,
        policy: ScientificInstitutionPolicy | None = None,
        reason: str = "institution-level scientific mission portfolio adapted",
    ) -> InstitutionPortfolioAdaptationResult:
        policy = policy or ScientificInstitutionPolicy()

        if institution.state not in {
            ScientificInstitutionState.PLANNED,
            ScientificInstitutionState.ACTIVE,
            ScientificInstitutionState.PAUSED,
        }:
            raise ValueError(
                "institution state does not allow mission portfolio adaptation."
            )

        scored: list[ScientificMissionPortfolioEntry] = []

        for mission in institution.missions:
            if mission.state is MissionPortfolioState.RETIRED:
                scored.append(mission)
                continue

            score = self.calculate_portfolio_score(
                strategic_value=mission.strategic_value,
                diversity_value=mission.diversity_value,
                institutional_alignment=mission.institutional_alignment,
                coordination_value=mission.coordination_value,
                memory_support=mission.memory_support,
                estimated_allocation=mission.estimated_allocation,
                policy=policy,
            )
            scored.append(replace(mission, portfolio_score=score))

        eligible = [
            mission
            for mission in scored
            if mission.state is not MissionPortfolioState.RETIRED
        ]

        ranked = sorted(
            eligible,
            key=lambda mission: (
                -float(mission.portfolio_score),
                mission.mission_id,
            ),
        )

        selected: list[str] = []
        allocation = 0.0

        for mission in ranked:
            if (
                policy.maximum_active_missions is not None
                and len(selected) >= policy.maximum_active_missions
            ):
                break

            candidate_allocation = (
                allocation + mission.estimated_allocation
            )

            if (
                policy.maximum_total_allocation is not None
                and candidate_allocation > policy.maximum_total_allocation
            ):
                continue

            if self._conflicts_with_selected(
                mission=mission,
                selected_ids=set(selected),
                mission_map=institution.mission_map(),
            ):
                continue

            selected.append(mission.mission_id)
            allocation = candidate_allocation

        if len(selected) < policy.minimum_active_missions:
            raise ValueError(
                "mission portfolio adaptation cannot satisfy minimum_active_missions."
            )

        selected_set = set(selected)
        deferred: list[str] = []
        updated_missions: list[ScientificMissionPortfolioEntry] = []

        for mission in scored:
            if mission.state is MissionPortfolioState.RETIRED:
                updated_missions.append(mission)
                continue

            if mission.mission_id in selected_set:
                updated = replace(
                    mission,
                    state=MissionPortfolioState.ACTIVE,
                )
            else:
                updated = replace(
                    mission,
                    state=MissionPortfolioState.DEFERRED,
                )
                deferred.append(mission.mission_id)

            updated_missions.append(updated)

        updated_institution = replace(
            institution,
            missions=tuple(
                sorted(
                    updated_missions,
                    key=lambda mission: mission.mission_id,
                )
            ),
        )

        updated_institution = self._append_event(
            updated_institution,
            kind=ScientificInstitutionEventKind.PORTFOLIO_ADAPTED,
            subject_id=institution.institution_id,
            detail=(
                f"{reason}; active={','.join(sorted(selected))}; "
                f"allocation={allocation!r}"
            ),
        )

        return InstitutionPortfolioAdaptationResult(
            institution=updated_institution,
            active_mission_ids=tuple(sorted(selected)),
            deferred_mission_ids=tuple(sorted(deferred)),
            metrics=self.metrics(updated_institution),
        )

    def change_mission_state(
        self,
        *,
        institution: ScientificInstitutionRecord,
        mission_id: str,
        to_state: MissionPortfolioState,
        reason: str,
        policy: ScientificInstitutionPolicy | None = None,
    ) -> ScientificInstitutionRecord:
        policy = policy or ScientificInstitutionPolicy()

        mission = self._require_mission(
            institution,
            mission_id,
        )

        if (
            mission.state is MissionPortfolioState.RETIRED
            and to_state is not MissionPortfolioState.RETIRED
        ):
            raise ValueError("retired scientific mission is terminal.")

        updated_mission = replace(
            mission,
            state=to_state,
        )

        candidate = replace(
            institution,
            missions=self._replace_mission(
                institution.missions,
                updated_mission,
            ),
        )

        active_count = sum(
            item.state is MissionPortfolioState.ACTIVE
            for item in candidate.missions
        )

        if (
            institution.state is ScientificInstitutionState.ACTIVE
            and active_count < policy.minimum_active_missions
        ):
            raise ValueError(
                "operation would violate minimum_active_missions."
            )

        return self._append_event(
            candidate,
            kind=ScientificInstitutionEventKind.MISSION_STATE_CHANGED,
            subject_id=mission_id,
            detail=(
                f"{mission.state.value}->{to_state.value}: {reason}"
            ),
        )

    def complete(
        self,
        *,
        institution: ScientificInstitutionRecord,
        reason: str = "scientific institution completed",
    ) -> ScientificInstitutionRecord:
        if institution.state not in {
            ScientificInstitutionState.ACTIVE,
            ScientificInstitutionState.PAUSED,
        }:
            raise ValueError("only active or paused institution can complete.")

        return self._append_event(
            replace(
                institution,
                state=ScientificInstitutionState.COMPLETED,
            ),
            kind=ScientificInstitutionEventKind.COMPLETED,
            subject_id=institution.institution_id,
            detail=reason,
        )

    def stop(
        self,
        *,
        institution: ScientificInstitutionRecord,
        reason: str,
    ) -> ScientificInstitutionRecord:
        if institution.state not in {
            ScientificInstitutionState.ACTIVE,
            ScientificInstitutionState.PAUSED,
        }:
            raise ValueError("only active or paused institution can stop.")

        return self._append_event(
            replace(
                institution,
                state=ScientificInstitutionState.STOPPED,
            ),
            kind=ScientificInstitutionEventKind.STOPPED,
            subject_id=institution.institution_id,
            detail=reason,
        )

    def cancel(
        self,
        *,
        institution: ScientificInstitutionRecord,
        reason: str,
    ) -> ScientificInstitutionRecord:
        if institution.state in {
            ScientificInstitutionState.COMPLETED,
            ScientificInstitutionState.CANCELLED,
        }:
            raise ValueError(
                "completed/cancelled institution cannot be cancelled."
            )

        return self._append_event(
            replace(
                institution,
                state=ScientificInstitutionState.CANCELLED,
            ),
            kind=ScientificInstitutionEventKind.CANCELLED,
            subject_id=institution.institution_id,
            detail=reason,
        )

    def metrics(
        self,
        institution: ScientificInstitutionRecord,
    ) -> ScientificInstitutionMetrics:
        active = [
            mission
            for mission in institution.missions
            if mission.state is MissionPortfolioState.ACTIVE
        ]

        active_scores = [
            float(mission.portfolio_score)
            for mission in active
            if mission.portfolio_score is not None
        ]

        active_domains = {
            domain
            for mission in active
            for domain in mission.domains
        }

        return ScientificInstitutionMetrics(
            mission_count=len(institution.missions),
            active_count=len(active),
            paused_count=sum(
                mission.state is MissionPortfolioState.PAUSED
                for mission in institution.missions
            ),
            deferred_count=sum(
                mission.state is MissionPortfolioState.DEFERRED
                for mission in institution.missions
            ),
            retired_count=sum(
                mission.state is MissionPortfolioState.RETIRED
                for mission in institution.missions
            ),
            active_total_allocation=sum(
                mission.estimated_allocation
                for mission in active
            ),
            active_domain_count=len(active_domains),
            mean_active_portfolio_score=(
                mean(active_scores)
                if active_scores
                else None
            ),
        )

    @staticmethod
    def _conflicts_with_selected(
        *,
        mission: ScientificMissionPortfolioEntry,
        selected_ids: set[str],
        mission_map,
    ) -> bool:
        if set(mission.conflicting_mission_ids) & selected_ids:
            return True

        for selected_id in selected_ids:
            selected = mission_map[selected_id]
            if mission.mission_id in selected.conflicting_mission_ids:
                return True

        return False

    def _require_mission(
        self,
        institution: ScientificInstitutionRecord,
        mission_id: str,
    ) -> ScientificMissionPortfolioEntry:
        try:
            return institution.mission_map()[mission_id]
        except KeyError as exc:
            raise KeyError(
                f"unknown mission: {mission_id}"
            ) from exc

    @staticmethod
    def _replace_mission(
        missions: tuple[ScientificMissionPortfolioEntry, ...],
        updated: ScientificMissionPortfolioEntry,
    ) -> tuple[ScientificMissionPortfolioEntry, ...]:
        return tuple(
            sorted(
                (
                    updated
                    if mission.mission_id == updated.mission_id
                    else mission
                    for mission in missions
                ),
                key=lambda mission: mission.mission_id,
            )
        )

    def _append_event(
        self,
        institution: ScientificInstitutionRecord,
        *,
        kind: ScientificInstitutionEventKind,
        subject_id: str,
        detail: str,
    ) -> ScientificInstitutionRecord:
        parent = (
            institution.events[-1].event_sha256
            if institution.events
            else None
        )

        event = ScientificInstitutionEvent.build(
            sequence=len(institution.events) + 1,
            kind=kind,
            subject_id=subject_id,
            detail=detail,
            parent_event_sha256=parent,
        )

        return self._seal(
            replace(
                institution,
                events=(*institution.events, event),
            )
        )

    @staticmethod
    def _seal(
        institution: ScientificInstitutionRecord,
    ) -> ScientificInstitutionRecord:
        payload = {
            "institution_id": institution.institution_id,
            "mission_memory_sha256": institution.mission_memory_sha256,
            "state": institution.state.value,
            "missions": [
                {
                    "mission_id": mission.mission_id,
                    "objective": mission.objective,
                    "state": mission.state.value,
                    "strategic_value": mission.strategic_value,
                    "diversity_value": mission.diversity_value,
                    "institutional_alignment": mission.institutional_alignment,
                    "coordination_value": mission.coordination_value,
                    "memory_support": mission.memory_support,
                    "estimated_allocation": mission.estimated_allocation,
                    "portfolio_score": mission.portfolio_score,
                    "domains": list(mission.domains),
                    "complementary_mission_ids": list(
                        mission.complementary_mission_ids
                    ),
                    "conflicting_mission_ids": list(
                        mission.conflicting_mission_ids
                    ),
                    "metadata": list(mission.metadata),
                }
                for mission in institution.missions
            ],
            "events": [
                event.event_sha256
                for event in institution.events
            ],
        }

        digest = sha256(
            json.dumps(
                payload,
                sort_keys=True,
                separators=(",", ":"),
            ).encode("utf-8")
        ).hexdigest()

        return replace(
            institution,
            institution_sha256=digest,
        )
