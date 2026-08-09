from dataclasses import replace
import math

import pytest

from kernel.exceptions import ValidationError
import scientific_discovery

from scientific_discovery import (
    DiscoveryCandidateBatch,
    DiscoveryCandidateKind,
    DiscoveryScope,
    DiscoverySignal,
    DiscoverySourceRole,
    ScientificArtifactRef,
    ScientificDiscoveryCandidate,
    validate_candidate_batch,
    validate_m1_public_api,
)


def source(
    artifact_id="ARTIFACT-1",
    digest="a" * 64,
    role=DiscoverySourceRole.PRIMARY,
):
    return ScientificArtifactRef(
        artifact_type="phase-l-architecture-snapshot",
        artifact_id=artifact_id,
        artifact_sha256=digest,
        role=role,
    )


def signal(
    signal_id="SIGNAL-1",
    metric_id="gap_js_divergence",
    value=0.125,
    strength=0.8,
):
    return DiscoverySignal(
        signal_id=signal_id,
        metric_id=metric_id,
        value=value,
        strength=strength,
        description="Observed cross-scale separation.",
    )


def candidate(
    candidate_id="DISCOVERY-CANDIDATE-1",
    sources=None,
    signals=None,
):
    return ScientificDiscoveryCandidate(
        candidate_id=candidate_id,
        kind=DiscoveryCandidateKind.PATTERN,
        title="Cross-scale gap-geometry pattern",
        statement=(
            "Observed gap geometry exhibits a repeatable "
            "cross-scale structural separation."
        ),
        scope=DiscoveryScope(
            domain="prime-gap-geometry",
            coordinates=(
                ("scale", "cross-scale"),
                ("representation", "normalized-gap"),
            ),
        ),
        sources=tuple(
            (source(),)
            if sources is None
            else sources
        ),
        signals=tuple(
            (signal(),)
            if signals is None
            else signals
        ),
        salience=0.85,
        novelty=0.75,
        reproducibility=0.90,
        tags=("prime-gap", "cross-scale"),
    )


def batch(candidates=None, source_artifacts=None):
    return DiscoveryCandidateBatch(
        batch_id="DISCOVERY-BATCH-M1",
        program_id="PROGRAM-M1",
        program_sha256="f" * 64,
        source_artifacts=tuple(
            (source(),)
            if source_artifacts is None
            else source_artifacts
        ),
        candidates=tuple(
            (candidate(),)
            if candidates is None
            else candidates
        ),
    )


def test_public_api():
    validate_m1_public_api(scientific_discovery)


def test_source_sha_normalized():
    item = source(digest="A" * 64)
    assert item.artifact_sha256 == "a" * 64


def test_source_key():
    item = source()
    assert item.key == (
        "phase-l-architecture-snapshot",
        "ARTIFACT-1",
        "a" * 64,
    )


def test_source_bad_sha_rejected():
    with pytest.raises(ValidationError):
        source(digest="bad")


def test_source_bad_role_rejected():
    with pytest.raises(ValidationError):
        ScientificArtifactRef(
            "artifact",
            "A",
            "a" * 64,
            "primary",
        )


def test_signal_sha():
    assert len(signal().signal_sha256) == 64


def test_signal_strength_low_rejected():
    with pytest.raises(ValidationError):
        signal(strength=-0.1)


def test_signal_strength_high_rejected():
    with pytest.raises(ValidationError):
        signal(strength=1.1)


def test_signal_nan_rejected():
    with pytest.raises(ValidationError):
        signal(value=math.nan)


def test_signal_inf_rejected():
    with pytest.raises(ValidationError):
        signal(value=math.inf)


def test_scope_coordinate_order_invariant():
    a = DiscoveryScope(
        "domain",
        (
            ("b", "2"),
            ("a", "1"),
        ),
    )
    b = DiscoveryScope(
        "domain",
        (
            ("a", "1"),
            ("b", "2"),
        ),
    )
    assert a == b


def test_scope_duplicate_keys_rejected():
    with pytest.raises(ValidationError):
        DiscoveryScope(
            "domain",
            (
                ("a", "1"),
                ("a", "2"),
            ),
        )


def test_candidate_sha():
    assert len(candidate().candidate_sha256) == 64


def test_candidate_id_not_identity():
    a = candidate(candidate_id="A")
    b = candidate(candidate_id="B")
    assert a.candidate_sha256 == b.candidate_sha256


def test_candidate_source_order_invariant():
    s1 = source("A", "a" * 64)
    s2 = source("B", "b" * 64)
    a = candidate(sources=(s1, s2))
    b = candidate(sources=(s2, s1))
    assert a.candidate_sha256 == b.candidate_sha256


def test_candidate_signal_order_invariant():
    x = signal("X", "m1", 1.0, 0.5)
    y = signal("Y", "m2", 2.0, 0.6)
    a = candidate(signals=(x, y))
    b = candidate(signals=(y, x))
    assert a.candidate_sha256 == b.candidate_sha256


def test_candidate_requires_source():
    with pytest.raises(ValidationError):
        candidate(sources=())


def test_candidate_requires_signal():
    with pytest.raises(ValidationError):
        candidate(signals=())


def test_candidate_duplicate_source_rejected():
    s = source()
    with pytest.raises(ValidationError):
        candidate(sources=(s, s))


def test_candidate_duplicate_signal_id_rejected():
    x = signal("X", "m1", 1.0, 0.5)
    y = signal("X", "m2", 2.0, 0.6)
    with pytest.raises(ValidationError):
        candidate(signals=(x, y))


def test_candidate_salience_bounds():
    with pytest.raises(ValidationError):
        replace(candidate(), salience=1.1)


def test_candidate_novelty_bounds():
    with pytest.raises(ValidationError):
        replace(candidate(), novelty=-0.1)


def test_candidate_reproducibility_bounds():
    with pytest.raises(ValidationError):
        replace(candidate(), reproducibility=1.5)


def test_candidate_tags_canonicalized():
    item = replace(
        candidate(),
        tags=("z", "a", "z"),
    )
    assert item.tags == ("a", "z")


def test_batch_sha():
    assert len(batch().batch_sha256) == 64


def test_batch_id_not_identity():
    a = batch()
    b = replace(a, batch_id="OTHER")
    assert a.batch_sha256 == b.batch_sha256


def test_batch_candidate_order_invariant():
    c1 = candidate(
        "C1",
        sources=(source("A", "a" * 64),),
    )
    c2 = candidate(
        "C2",
        sources=(source("B", "b" * 64),),
    )
    sources = (
        source("A", "a" * 64),
        source("B", "b" * 64),
    )
    a = batch(
        candidates=(c1, c2),
        source_artifacts=sources,
    )
    b = batch(
        candidates=(c2, c1),
        source_artifacts=tuple(reversed(sources)),
    )
    assert a.batch_sha256 == b.batch_sha256


def test_batch_requires_source_artifacts():
    with pytest.raises(ValidationError):
        batch(source_artifacts=())


def test_batch_requires_candidates():
    with pytest.raises(ValidationError):
        batch(candidates=())


def test_batch_duplicate_source_rejected():
    s = source()
    with pytest.raises(ValidationError):
        batch(source_artifacts=(s, s))


def test_batch_duplicate_scientific_candidate_rejected():
    c1 = candidate(candidate_id="C1")
    c2 = candidate(candidate_id="C2")
    with pytest.raises(ValidationError):
        batch(candidates=(c1, c2))


def test_candidate_source_must_belong_to_batch():
    outside = source("OUTSIDE", "b" * 64)
    c = candidate(sources=(outside,))
    with pytest.raises(ValidationError):
        batch(candidates=(c,))


def test_validate_candidate_batch():
    validate_candidate_batch(batch())


def test_duplicate_candidate_ids_rejected_by_validation():
    s1 = source("A", "a" * 64)
    s2 = source("B", "b" * 64)
    c1 = candidate(
        candidate_id="SAME",
        sources=(s1,),
    )
    c2 = replace(
        candidate(
            candidate_id="SAME",
            sources=(s2,),
        ),
        statement="A scientifically distinct second candidate.",
    )
    item = batch(
        candidates=(c1, c2),
        source_artifacts=(s1, s2),
    )
    with pytest.raises(ValidationError):
        validate_candidate_batch(item)


def test_candidate_kind_values():
    assert DiscoveryCandidateKind.PATTERN.value == "pattern"
    assert DiscoveryCandidateKind.ANOMALY.value == "anomaly"
    assert DiscoveryCandidateKind.REGIME.value == "regime"
    assert DiscoveryCandidateKind.RELATIONSHIP.value == "relationship"
    assert DiscoveryCandidateKind.INVARIANT.value == "invariant"
    assert (
        DiscoveryCandidateKind.PREDICTIVE_SIGNAL.value
        == "predictive_signal"
    )


def test_candidate_to_dict_contains_sha():
    item = candidate()
    assert (
        item.to_dict()["candidate_sha256"]
        == item.candidate_sha256
    )


def test_batch_to_dict_contains_sha():
    item = batch()
    assert item.to_dict()["batch_sha256"] == item.batch_sha256
