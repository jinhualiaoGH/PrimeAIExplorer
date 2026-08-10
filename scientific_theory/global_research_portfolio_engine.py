from __future__ import annotations

from dataclasses import replace
from hashlib import sha256
import json
from statistics import mean

from .global_research_portfolio_contracts import (
    FederationPortfolioState,
    GlobalPortfolioAdaptationResult,
    GlobalPortfolioEvent,
    GlobalPortfolioEventKind,
    GlobalPortfolioMetrics,
    GlobalPortfolioPolicy,
    GlobalPortfolioState,
    GlobalResearchPortfolioRecord,
    ScientificFederationPortfolioEntry,
)


class GlobalResearchPortfolioEngine:
    """
    Govern multiple scientific federations under a global research portfolio.

    N18 coordinates federation-level strategy and shared scientific resources.
    It does not establish scientific truth and does not execute lower-level science.
    """

    def register(
        self,
        *,
        portfolio_id: str,
        federation_memory_sha256: str,
        federations: tuple[ScientificFederationPortfolioEntry, ...],
        reason: str = "global research portfolio registered",
    ) -> GlobalResearchPortfolioRecord:
        if not portfolio_id or not portfolio_id.strip():
            raise ValueError("portfolio_id must be non-empty.")

        if not federation_memory_sha256 or not federation_memory_sha256.strip():
            raise ValueError(
                "federation_memory_sha256 must be non-empty."
            )

        if not federations:
            raise ValueError(
                "global research portfolio must contain at least one federation."
            )

        ordered = tuple(
            sorted(
                federations,
                key=lambda item: item.federation_id,
            )
        )

        ids = [item.federation_id for item in ordered]

        if len(ids) != len(set(ids)):
            raise ValueError(
                "duplicate federation_id in global research portfolio."
            )

        known = set(ids)

        for item in ordered:
            unknown_complements = (
                set(item.complementary_federation_ids) - known
            )
            unknown_conflicts = (
                set(item.conflicting_federation_ids) - known
            )

            if unknown_complements:
                raise ValueError(
                    f"unknown complementary federation(s) for "
                    f"{item.federation_id}: "
                    + ", ".join(sorted(unknown_complements))
                )

            if unknown_conflicts:
                raise ValueError(
                    f"unknown conflicting federation(s) for "
                    f"{item.federation_id}: "
                    + ", ".join(sorted(unknown_conflicts))
                )

        portfolio = GlobalResearchPortfolioRecord(
            portfolio_id=portfolio_id,
            federation_memory_sha256=federation_memory_sha256,
            state=GlobalPortfolioState.PLANNED,
            federations=ordered,
        )

        return self._append_event(
            portfolio,
            kind=GlobalPortfolioEventKind.REGISTERED,
            subject_id=portfolio_id,
            detail=reason,
        )

    def start(
        self,
        *,
        portfolio: GlobalResearchPortfolioRecord,
        reason: str = "global research portfolio started",
    ) -> GlobalResearchPortfolioRecord:
        if portfolio.state is not GlobalPortfolioState.PLANNED:
            raise ValueError("only planned global portfolio can start.")

        return self._append_event(
            replace(
                portfolio,
                state=GlobalPortfolioState.ACTIVE,
            ),
            kind=GlobalPortfolioEventKind.STARTED,
            subject_id=portfolio.portfolio_id,
            detail=reason,
        )

    def pause(
        self,
        *,
        portfolio: GlobalResearchPortfolioRecord,
        policy: GlobalPortfolioPolicy | None = None,
        reason: str = "global research portfolio paused",
    ) -> GlobalResearchPortfolioRecord:
        policy = policy or GlobalPortfolioPolicy()

        if not policy.allow_pause_resume:
            raise ValueError("policy does not allow pause/resume.")

        if portfolio.state is not GlobalPortfolioState.ACTIVE:
            raise ValueError("only active global portfolio can pause.")

        return self._append_event(
            replace(
                portfolio,
                state=GlobalPortfolioState.PAUSED,
            ),
            kind=GlobalPortfolioEventKind.PAUSED,
            subject_id=portfolio.portfolio_id,
            detail=reason,
        )

    def resume(
        self,
        *,
        portfolio: GlobalResearchPortfolioRecord,
        policy: GlobalPortfolioPolicy | None = None,
        reason: str = "global research portfolio resumed",
    ) -> GlobalResearchPortfolioRecord:
        policy = policy or GlobalPortfolioPolicy()

        if not policy.allow_pause_resume:
            raise ValueError("policy does not allow pause/resume.")

        if portfolio.state is not GlobalPortfolioState.PAUSED:
            raise ValueError("only paused global portfolio can resume.")

        return self._append_event(
            replace(
                portfolio,
                state=GlobalPortfolioState.ACTIVE,
            ),
            kind=GlobalPortfolioEventKind.RESUMED,
            subject_id=portfolio.portfolio_id,
            detail=reason,
        )

    @staticmethod
    def calculate_global_score(
        *,
        global_alignment: float,
        diversity_value: float,
        evidence_maturity: float,
        coordination_value: float,
        resilience_value: float,
        estimated_allocation: float,
        policy: GlobalPortfolioPolicy | None = None,
    ) -> float:
        policy = policy or GlobalPortfolioPolicy()

        return (
            policy.global_alignment_weight * float(global_alignment)
            + policy.federation_diversity_weight * float(diversity_value)
            + policy.evidence_maturity_weight * float(evidence_maturity)
            + policy.coordination_value_weight * float(coordination_value)
            + policy.resilience_weight * float(resilience_value)
            - policy.cost_weight * float(estimated_allocation)
        )

    def adapt_portfolio(
        self,
        *,
        portfolio: GlobalResearchPortfolioRecord,
        policy: GlobalPortfolioPolicy | None = None,
        reason: str = "global federation portfolio adapted",
    ) -> GlobalPortfolioAdaptationResult:
        policy = policy or GlobalPortfolioPolicy()

        if portfolio.state not in {
            GlobalPortfolioState.PLANNED,
            GlobalPortfolioState.ACTIVE,
            GlobalPortfolioState.PAUSED,
        }:
            raise ValueError(
                "global portfolio state does not allow adaptation."
            )

        scored: list[ScientificFederationPortfolioEntry] = []

        for federation in portfolio.federations:
            if federation.state is FederationPortfolioState.RETIRED:
                scored.append(federation)
                continue

            score = self.calculate_global_score(
                global_alignment=federation.global_alignment,
                diversity_value=federation.diversity_value,
                evidence_maturity=federation.evidence_maturity,
                coordination_value=federation.coordination_value,
                resilience_value=federation.resilience_value,
                estimated_allocation=federation.estimated_allocation,
                policy=policy,
            )

            scored.append(
                replace(
                    federation,
                    global_score=score,
                )
            )

        eligible = [
            federation
            for federation in scored
            if federation.state is not FederationPortfolioState.RETIRED
        ]

        ranked = sorted(
            eligible,
            key=lambda federation: (
                -float(federation.global_score),
                federation.federation_id,
            ),
        )

        selected: list[str] = []
        allocation = 0.0
        federation_map = {
            item.federation_id: item
            for item in scored
        }

        for federation in ranked:
            if (
                policy.maximum_active_federations is not None
                and len(selected) >= policy.maximum_active_federations
            ):
                break

            candidate_allocation = (
                allocation + federation.estimated_allocation
            )

            if (
                policy.maximum_total_allocation is not None
                and candidate_allocation > policy.maximum_total_allocation
            ):
                continue

            if self._conflicts_with_selected(
                federation=federation,
                selected_ids=set(selected),
                federation_map=federation_map,
            ):
                continue

            selected.append(federation.federation_id)
            allocation = candidate_allocation

        if len(selected) < policy.minimum_active_federations:
            raise ValueError(
                "global portfolio adaptation cannot satisfy "
                "minimum_active_federations."
            )

        selected_set = set(selected)
        deferred: list[str] = []
        updated: list[ScientificFederationPortfolioEntry] = []

        for federation in scored:
            if federation.state is FederationPortfolioState.RETIRED:
                updated.append(federation)
                continue

            if federation.federation_id in selected_set:
                updated.append(
                    replace(
                        federation,
                        state=FederationPortfolioState.ACTIVE,
                    )
                )
            else:
                updated.append(
                    replace(
                        federation,
                        state=FederationPortfolioState.DEFERRED,
                    )
                )
                deferred.append(federation.federation_id)

        updated_portfolio = replace(
            portfolio,
            federations=tuple(
                sorted(
                    updated,
                    key=lambda item: item.federation_id,
                )
            ),
        )

        updated_portfolio = self._append_event(
            updated_portfolio,
            kind=GlobalPortfolioEventKind.PORTFOLIO_ADAPTED,
            subject_id=portfolio.portfolio_id,
            detail=(
                f"{reason}; active={','.join(sorted(selected))}; "
                f"allocation={allocation!r}"
            ),
        )

        return GlobalPortfolioAdaptationResult(
            portfolio=updated_portfolio,
            active_federation_ids=tuple(sorted(selected)),
            deferred_federation_ids=tuple(sorted(deferred)),
            metrics=self.metrics(updated_portfolio),
        )

    def change_federation_state(
        self,
        *,
        portfolio: GlobalResearchPortfolioRecord,
        federation_id: str,
        to_state: FederationPortfolioState,
        reason: str,
        policy: GlobalPortfolioPolicy | None = None,
    ) -> GlobalResearchPortfolioRecord:
        policy = policy or GlobalPortfolioPolicy()

        federation = self._require_federation(
            portfolio,
            federation_id,
        )

        if (
            federation.state is FederationPortfolioState.RETIRED
            and to_state is not FederationPortfolioState.RETIRED
        ):
            raise ValueError("retired federation portfolio entry is terminal.")

        updated = replace(
            federation,
            state=to_state,
        )

        candidate = replace(
            portfolio,
            federations=self._replace_federation(
                portfolio.federations,
                updated,
            ),
        )

        active_count = sum(
            item.state is FederationPortfolioState.ACTIVE
            for item in candidate.federations
        )

        if (
            portfolio.state is GlobalPortfolioState.ACTIVE
            and active_count < policy.minimum_active_federations
        ):
            raise ValueError(
                "operation would violate minimum_active_federations."
            )

        return self._append_event(
            candidate,
            kind=GlobalPortfolioEventKind.FEDERATION_STATE_CHANGED,
            subject_id=federation_id,
            detail=(
                f"{federation.state.value}->{to_state.value}: {reason}"
            ),
        )

    def complete(
        self,
        *,
        portfolio: GlobalResearchPortfolioRecord,
        reason: str = "global research portfolio completed",
    ) -> GlobalResearchPortfolioRecord:
        if portfolio.state not in {
            GlobalPortfolioState.ACTIVE,
            GlobalPortfolioState.PAUSED,
        }:
            raise ValueError(
                "only active or paused global portfolio can complete."
            )

        return self._append_event(
            replace(
                portfolio,
                state=GlobalPortfolioState.COMPLETED,
            ),
            kind=GlobalPortfolioEventKind.COMPLETED,
            subject_id=portfolio.portfolio_id,
            detail=reason,
        )

    def stop(
        self,
        *,
        portfolio: GlobalResearchPortfolioRecord,
        reason: str,
    ) -> GlobalResearchPortfolioRecord:
        if portfolio.state not in {
            GlobalPortfolioState.ACTIVE,
            GlobalPortfolioState.PAUSED,
        }:
            raise ValueError(
                "only active or paused global portfolio can stop."
            )

        return self._append_event(
            replace(
                portfolio,
                state=GlobalPortfolioState.STOPPED,
            ),
            kind=GlobalPortfolioEventKind.STOPPED,
            subject_id=portfolio.portfolio_id,
            detail=reason,
        )

    def cancel(
        self,
        *,
        portfolio: GlobalResearchPortfolioRecord,
        reason: str,
    ) -> GlobalResearchPortfolioRecord:
        if portfolio.state in {
            GlobalPortfolioState.COMPLETED,
            GlobalPortfolioState.CANCELLED,
        }:
            raise ValueError(
                "completed/cancelled global portfolio cannot be cancelled."
            )

        return self._append_event(
            replace(
                portfolio,
                state=GlobalPortfolioState.CANCELLED,
            ),
            kind=GlobalPortfolioEventKind.CANCELLED,
            subject_id=portfolio.portfolio_id,
            detail=reason,
        )

    def metrics(
        self,
        portfolio: GlobalResearchPortfolioRecord,
    ) -> GlobalPortfolioMetrics:
        active = [
            federation
            for federation in portfolio.federations
            if federation.state is FederationPortfolioState.ACTIVE
        ]

        active_scores = [
            float(federation.global_score)
            for federation in active
            if federation.global_score is not None
        ]

        active_domains = {
            domain
            for federation in active
            for domain in federation.domains
        }

        return GlobalPortfolioMetrics(
            federation_count=len(portfolio.federations),
            active_count=len(active),
            paused_count=sum(
                federation.state is FederationPortfolioState.PAUSED
                for federation in portfolio.federations
            ),
            deferred_count=sum(
                federation.state is FederationPortfolioState.DEFERRED
                for federation in portfolio.federations
            ),
            retired_count=sum(
                federation.state is FederationPortfolioState.RETIRED
                for federation in portfolio.federations
            ),
            active_total_allocation=sum(
                federation.estimated_allocation
                for federation in active
            ),
            active_domain_count=len(active_domains),
            mean_active_global_score=(
                mean(active_scores)
                if active_scores
                else None
            ),
        )

    @staticmethod
    def _conflicts_with_selected(
        *,
        federation: ScientificFederationPortfolioEntry,
        selected_ids: set[str],
        federation_map,
    ) -> bool:
        if set(federation.conflicting_federation_ids) & selected_ids:
            return True

        for selected_id in selected_ids:
            selected = federation_map[selected_id]

            if (
                federation.federation_id
                in selected.conflicting_federation_ids
            ):
                return True

        return False

    @staticmethod
    def _require_federation(
        portfolio: GlobalResearchPortfolioRecord,
        federation_id: str,
    ) -> ScientificFederationPortfolioEntry:
        try:
            return portfolio.federation_map()[federation_id]
        except KeyError as exc:
            raise KeyError(
                f"unknown federation: {federation_id}"
            ) from exc

    @staticmethod
    def _replace_federation(
        federations: tuple[ScientificFederationPortfolioEntry, ...],
        updated: ScientificFederationPortfolioEntry,
    ) -> tuple[ScientificFederationPortfolioEntry, ...]:
        return tuple(
            sorted(
                (
                    updated
                    if federation.federation_id == updated.federation_id
                    else federation
                    for federation in federations
                ),
                key=lambda federation: federation.federation_id,
            )
        )

    def _append_event(
        self,
        portfolio: GlobalResearchPortfolioRecord,
        *,
        kind: GlobalPortfolioEventKind,
        subject_id: str,
        detail: str,
    ) -> GlobalResearchPortfolioRecord:
        parent = (
            portfolio.events[-1].event_sha256
            if portfolio.events
            else None
        )

        event = GlobalPortfolioEvent.build(
            sequence=len(portfolio.events) + 1,
            kind=kind,
            subject_id=subject_id,
            detail=detail,
            parent_event_sha256=parent,
        )

        return self._seal(
            replace(
                portfolio,
                events=(*portfolio.events, event),
            )
        )

    @staticmethod
    def _seal(
        portfolio: GlobalResearchPortfolioRecord,
    ) -> GlobalResearchPortfolioRecord:
        payload = {
            "portfolio_id": portfolio.portfolio_id,
            "federation_memory_sha256": portfolio.federation_memory_sha256,
            "state": portfolio.state.value,
            "federations": [
                {
                    "federation_id": federation.federation_id,
                    "objective": federation.objective,
                    "strategy_sha256": federation.strategy_sha256,
                    "state": federation.state.value,
                    "global_alignment": federation.global_alignment,
                    "diversity_value": federation.diversity_value,
                    "evidence_maturity": federation.evidence_maturity,
                    "coordination_value": federation.coordination_value,
                    "resilience_value": federation.resilience_value,
                    "estimated_allocation": federation.estimated_allocation,
                    "global_score": federation.global_score,
                    "domains": list(federation.domains),
                    "complementary_federation_ids": list(
                        federation.complementary_federation_ids
                    ),
                    "conflicting_federation_ids": list(
                        federation.conflicting_federation_ids
                    ),
                    "metadata": list(federation.metadata),
                }
                for federation in portfolio.federations
            ],
            "events": [
                event.event_sha256
                for event in portfolio.events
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
            portfolio,
            portfolio_sha256=digest,
        )
