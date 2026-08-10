from __future__ import annotations

import pytest

from scientific_theory import (
    TheoryPortfolioEngine,
    TheoryPortfolioPolicy,
    TheoryPopulationState,
    validate_theory_portfolio_snapshot,
)


def seeded_portfolio():
    engine = TheoryPortfolioEngine()
    p = engine.empty()
    p = engine.register(portfolio=p, theory_id="T1", family_id="F1")
    p = engine.register(portfolio=p, theory_id="T2", family_id="F1")
    p = engine.register(portfolio=p, theory_id="T3", family_id="F2")
    p = engine.score(portfolio=p, theory_id="T1", score=0.90)
    p = engine.score(portfolio=p, theory_id="T2", score=0.70)
    p = engine.score(portfolio=p, theory_id="T3", score=0.80)
    return engine, p


def test_empty_portfolio_is_sealed():
    engine = TheoryPortfolioEngine()
    p = engine.empty()
    assert p.members == ()
    assert len(p.portfolio_sha256) == 64


def test_registration_is_deterministic_and_unique():
    engine = TheoryPortfolioEngine()
    p = engine.empty()
    p = engine.register(portfolio=p, theory_id="T2")
    p = engine.register(portfolio=p, theory_id="T1")
    assert [m.theory_id for m in p.members] == ["T1", "T2"]
    with pytest.raises(ValueError):
        engine.register(portfolio=p, theory_id="T1")


def test_score_updates_member():
    engine = TheoryPortfolioEngine()
    p = engine.register(portfolio=engine.empty(), theory_id="T1")
    p = engine.score(portfolio=p, theory_id="T1", score=0.5)
    assert p.member_map()["T1"].score == 0.5


def test_selection_retains_highest_scoring_theories():
    engine, p = seeded_portfolio()
    result = engine.apply_selection(portfolio=p, retain_count=2)
    assert result.retained_theory_ids == ("T1", "T3")
    assert result.challenged_theory_ids == ("T2",)
    assert result.metrics.active_population == 2
    assert result.metrics.challenged_population == 1


def test_selection_can_move_nonretained_theories_dormant():
    engine, p = seeded_portfolio()
    policy = TheoryPortfolioPolicy(preserve_challengers=False)
    result = engine.apply_selection(
        portfolio=p,
        retain_count=1,
        policy=policy,
    )
    assert result.retained_theory_ids == ("T1",)
    assert result.dormant_theory_ids == ("T2", "T3")


def test_population_floor_is_governed():
    engine, p = seeded_portfolio()
    with pytest.raises(ValueError):
        engine.apply_selection(
            portfolio=p,
            retain_count=0,
            policy=TheoryPortfolioPolicy(minimum_active_population=1),
        )


def test_maximum_active_population_is_governed():
    engine, p = seeded_portfolio()
    with pytest.raises(ValueError):
        engine.apply_selection(
            portfolio=p,
            retain_count=3,
            policy=TheoryPortfolioPolicy(
                minimum_active_population=1,
                maximum_active_population=2,
            ),
        )


def test_dormant_reactivation_can_be_blocked():
    engine, p = seeded_portfolio()
    p = engine.change_state(
        portfolio=p,
        theory_id="T2",
        to_state=TheoryPopulationState.DORMANT,
        reason="low relevance",
    )
    with pytest.raises(ValueError):
        engine.change_state(
            portfolio=p,
            theory_id="T2",
            to_state=TheoryPopulationState.ACTIVE,
            reason="reactivate",
            policy=TheoryPortfolioPolicy(allow_reactivation=False),
        )


def test_rejected_theory_is_terminal_by_default():
    engine, p = seeded_portfolio()
    p = engine.change_state(
        portfolio=p,
        theory_id="T2",
        to_state=TheoryPopulationState.REJECTED,
        reason="falsified under current evidence",
    )
    with pytest.raises(ValueError):
        engine.change_state(
            portfolio=p,
            theory_id="T2",
            to_state=TheoryPopulationState.ACTIVE,
            reason="reactivate",
        )


def test_rejected_reactivation_requires_explicit_policy():
    engine, p = seeded_portfolio()
    p = engine.change_state(
        portfolio=p,
        theory_id="T2",
        to_state=TheoryPopulationState.REJECTED,
        reason="rejected",
    )
    p = engine.change_state(
        portfolio=p,
        theory_id="T2",
        to_state=TheoryPopulationState.ACTIVE,
        reason="new decisive evidence",
        policy=TheoryPortfolioPolicy(
            allow_rejected_reactivation=True,
        ),
    )
    assert p.member_map()["T2"].state is TheoryPopulationState.ACTIVE


def test_successor_linkage_preserves_lineage():
    engine = TheoryPortfolioEngine()
    p = engine.empty()
    p = engine.register(
        portfolio=p,
        theory_id="T1",
        generation=1,
        family_id="F1",
    )
    p = engine.register(
        portfolio=p,
        theory_id="T2",
        generation=2,
        family_id="F1",
    )
    p = engine.link_successor(
        portfolio=p,
        predecessor_theory_id="T1",
        successor_theory_id="T2",
    )
    assert p.member_map()["T1"].successor_theory_id == "T2"
    assert p.member_map()["T2"].predecessor_theory_id == "T1"


def test_successor_generation_must_increase():
    engine = TheoryPortfolioEngine()
    p = engine.empty()
    p = engine.register(portfolio=p, theory_id="T1", generation=2)
    p = engine.register(portfolio=p, theory_id="T2", generation=2)
    with pytest.raises(ValueError):
        engine.link_successor(
            portfolio=p,
            predecessor_theory_id="T1",
            successor_theory_id="T2",
        )


def test_event_chain_is_append_only_and_linked():
    engine, p = seeded_portfolio()
    validate_theory_portfolio_snapshot(p)
    assert len(p.events) == 6
    for i in range(1, len(p.events)):
        assert (
            p.events[i].parent_event_sha256
            == p.events[i - 1].event_sha256
        )


def test_portfolio_hash_changes_when_portfolio_changes():
    engine = TheoryPortfolioEngine()
    p1 = engine.empty()
    p2 = engine.register(portfolio=p1, theory_id="T1")
    assert p1.portfolio_sha256 != p2.portfolio_sha256


def test_metrics_report_population_structure():
    engine, p = seeded_portfolio()
    metrics = engine.metrics(p)
    assert metrics.population_size == 3
    assert metrics.active_population == 3
    assert metrics.scored_population == 3
    assert metrics.family_count == 2
    assert metrics.score_mean == pytest.approx(0.8)
    assert metrics.score_spread == pytest.approx(0.2)


def test_terminal_theory_cannot_be_rescored():
    engine, p = seeded_portfolio()
    p = engine.change_state(
        portfolio=p,
        theory_id="T1",
        to_state=TheoryPopulationState.SUPERSEDED,
        reason="successor dominates current portfolio",
    )
    with pytest.raises(ValueError):
        engine.score(portfolio=p, theory_id="T1", score=1.0)


def test_unknown_theory_is_rejected():
    engine = TheoryPortfolioEngine()
    with pytest.raises(KeyError):
        engine.score(
            portfolio=engine.empty(),
            theory_id="missing",
            score=1.0,
        )


def test_selection_requires_enough_scored_theories():
    engine = TheoryPortfolioEngine()
    p = engine.empty()
    p = engine.register(portfolio=p, theory_id="T1")
    p = engine.register(portfolio=p, theory_id="T2")
    p = engine.score(portfolio=p, theory_id="T1", score=1.0)
    with pytest.raises(ValueError):
        engine.apply_selection(portfolio=p, retain_count=2)


def test_selection_tie_break_is_deterministic():
    engine = TheoryPortfolioEngine()
    p = engine.empty()
    for theory_id in ("T2", "T1"):
        p = engine.register(portfolio=p, theory_id=theory_id)
        p = engine.score(portfolio=p, theory_id=theory_id, score=1.0)
    result = engine.apply_selection(portfolio=p, retain_count=1)
    assert result.retained_theory_ids == ("T1",)


def test_population_state_does_not_encode_truth():
    forbidden = {
        "true",
        "proven",
        "confirmed",
        "accepted_truth",
        "scientifically_proven",
    }
    values = {state.value for state in TheoryPopulationState}
    assert forbidden.isdisjoint(values)


def test_selection_does_not_claim_truth():
    engine, p = seeded_portfolio()
    result = engine.apply_selection(portfolio=p, retain_count=1)
    retained = result.portfolio.member_map()["T1"]
    assert retained.state is TheoryPopulationState.ACTIVE


def test_family_count_ignores_none():
    engine = TheoryPortfolioEngine()
    p = engine.empty()
    p = engine.register(portfolio=p, theory_id="T1")
    p = engine.register(portfolio=p, theory_id="T2", family_id="F")
    assert engine.metrics(p).family_count == 1


def test_lineage_edge_count():
    engine = TheoryPortfolioEngine()
    p = engine.empty()
    p = engine.register(portfolio=p, theory_id="T1", generation=1)
    p = engine.register(portfolio=p, theory_id="T2", generation=2)
    p = engine.link_successor(
        portfolio=p,
        predecessor_theory_id="T1",
        successor_theory_id="T2",
    )
    assert engine.metrics(p).lineage_edge_count == 1


def test_validation_rejects_unknown_lineage_reference():
    engine = TheoryPortfolioEngine()
    p = engine.empty()
    p = engine.register(
        portfolio=p,
        theory_id="T1",
        generation=2,
        predecessor_theory_id="UNKNOWN",
    )
    with pytest.raises(ValueError):
        validate_theory_portfolio_snapshot(p)


def test_event_sequence_is_stable():
    engine, p = seeded_portfolio()
    assert [e.sequence for e in p.events] == list(range(1, 7))


def test_policy_validation_rejects_invalid_bounds():
    with pytest.raises(ValueError):
        TheoryPortfolioPolicy(
            minimum_active_population=3,
            maximum_active_population=2,
        )


def test_full_population_dynamics_smoke():
    engine, p = seeded_portfolio()
    result = engine.apply_selection(portfolio=p, retain_count=2)
    p = result.portfolio
    p = engine.change_state(
        portfolio=p,
        theory_id="T2",
        to_state=TheoryPopulationState.DORMANT,
        reason="temporarily low relevance",
    )
    p = engine.change_state(
        portfolio=p,
        theory_id="T2",
        to_state=TheoryPopulationState.ACTIVE,
        reason="new evidence",
    )
    validate_theory_portfolio_snapshot(p)
    assert engine.metrics(p).population_size == 3
