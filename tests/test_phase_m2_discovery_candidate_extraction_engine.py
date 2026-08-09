from dataclasses import replace
import math

import pytest

from kernel.exceptions import ValidationError
from scientific_discovery import (
    CandidateExtractionPolicy,
    DiscoveryCandidateKind,
    DiscoveryObservation,
    DiscoverySourceRole,
    ObservationRelation,
    ScientificArtifactRef,
    ScientificDiscoveryCandidateExtractor,
    validate_extraction_inputs,
)


def source(
    artifact_id="ARTIFACT-A",
    digest="a" * 64,
):
    return ScientificArtifactRef(
        artifact_type="phase-l-architecture-snapshot",
        artifact_id=artifact_id,
        artifact_sha256=digest,
        role=DiscoverySourceRole.PRIMARY,
    )


def observation(
    observation_id="OBS-1",
    metric_id="gap_js_divergence",
    value=0.20,
    reference_value=0.05,
    strength=0.8,
    relation=ObservationRelation.ABOVE_EXPECTED,
    artifact_sha256="a" * 64,
):
    return DiscoveryObservation(
        observation_id=observation_id,
        metric_id=metric_id,
        value=value,
        reference_value=reference_value,
        strength=strength,
        relation=relation,
        artifact_sha256=artifact_sha256,
        description="Synthetic M2 observation.",
    )


def extract(
    observations=None,
    sources=None,
    policy=None,
):
    observations = (
        (observation(),)
        if observations is None
        else observations
    )
    sources = (
        (source(),)
        if sources is None
        else sources
    )
    return ScientificDiscoveryCandidateExtractor().extract(
        program_id="PROGRAM-M2",
        program_sha256="f" * 64,
        domain="prime-gap-geometry",
        source_artifacts=tuple(sources),
        observations=tuple(observations),
        policy=policy,
    )


def test_observation_sha():
    assert len(observation().observation_sha256) == 64


def test_observation_delta():
    item = observation(value=0.20, reference_value=0.05)
    assert item.delta == pytest.approx(0.15)


def test_observation_strength_bounds():
    with pytest.raises(ValidationError):
        observation(strength=1.1)


def test_observation_nan_rejected():
    with pytest.raises(ValidationError):
        observation(value=math.nan)


def test_observation_bad_relation_rejected():
    with pytest.raises(ValidationError):
        DiscoveryObservation(
            "OBS",
            "metric",
            1.0,
            0.0,
            0.5,
            "shift",
            "a" * 64,
        )


def test_policy_sha():
    assert len(CandidateExtractionPolicy().policy_sha256) == 64


def test_extract_batch_sha():
    batch, result = extract()
    assert len(batch.batch_sha256) == 64


def test_extract_result_sha():
    batch, result = extract()
    assert len(result.extraction_sha256) == 64


def test_extract_creates_candidate():
    batch, result = extract()
    assert len(batch.candidates) == 1


def test_above_expected_maps_pattern():
    batch, result = extract()
    assert batch.candidates[0].kind is DiscoveryCandidateKind.PATTERN


def test_shift_maps_regime():
    batch, result = extract(
        observations=(
            observation(
                relation=ObservationRelation.SHIFT,
            ),
        )
    )
    assert batch.candidates[0].kind is DiscoveryCandidateKind.REGIME


def test_stable_maps_invariant():
    batch, result = extract(
        observations=(
            observation(
                relation=ObservationRelation.STABLE,
            ),
        )
    )
    assert batch.candidates[0].kind is DiscoveryCandidateKind.INVARIANT


def test_discontinuity_maps_anomaly():
    batch, result = extract(
        observations=(
            observation(
                relation=ObservationRelation.DISCONTINUITY,
            ),
        )
    )
    assert batch.candidates[0].kind is DiscoveryCandidateKind.ANOMALY


def test_association_maps_relationship():
    batch, result = extract(
        observations=(
            observation(
                relation=ObservationRelation.ASSOCIATION,
            ),
        )
    )
    assert batch.candidates[0].kind is DiscoveryCandidateKind.RELATIONSHIP


def test_same_metric_relation_merges():
    observations = (
        observation(
            observation_id="OBS-1",
            strength=0.8,
        ),
        observation(
            observation_id="OBS-2",
            value=0.25,
            strength=0.9,
        ),
    )
    batch, result = extract(observations=observations)
    assert len(batch.candidates) == 1
    assert len(batch.candidates[0].signals) == 2


def test_merge_can_be_disabled():
    observations = (
        observation(
            observation_id="OBS-1",
            strength=0.8,
        ),
        observation(
            observation_id="OBS-2",
            value=0.25,
            strength=0.9,
        ),
    )
    batch, result = extract(
        observations=observations,
        policy=CandidateExtractionPolicy(
            merge_same_metric_relation=False,
        ),
    )
    assert len(batch.candidates) == 2


def test_different_relations_do_not_merge():
    observations = (
        observation(
            observation_id="OBS-1",
            relation=ObservationRelation.ABOVE_EXPECTED,
        ),
        observation(
            observation_id="OBS-2",
            relation=ObservationRelation.SHIFT,
        ),
    )
    batch, result = extract(observations=observations)
    assert len(batch.candidates) == 2


def test_weak_observation_filtered():
    observations = (
        observation(
            observation_id="WEAK",
            strength=0.2,
        ),
        observation(
            observation_id="STRONG",
            strength=0.9,
        ),
    )
    batch, result = extract(
        observations=observations,
        policy=CandidateExtractionPolicy(
            minimum_strength=0.5,
        ),
    )
    assert len(batch.candidates[0].signals) == 1
    assert batch.candidates[0].signals[0].signal_id == "STRONG"


def test_all_weak_rejected():
    with pytest.raises(ValidationError):
        extract(
            observations=(
                observation(strength=0.2),
            ),
            policy=CandidateExtractionPolicy(
                minimum_strength=0.5,
            ),
        )


def test_candidate_salience_is_mean_strength():
    observations = (
        observation(
            observation_id="OBS-1",
            strength=0.8,
        ),
        observation(
            observation_id="OBS-2",
            value=0.25,
            strength=0.6,
        ),
    )
    batch, result = extract(observations=observations)
    assert batch.candidates[0].salience == pytest.approx(0.7)


def test_candidate_default_novelty_from_policy():
    batch, result = extract(
        policy=CandidateExtractionPolicy(
            default_novelty=0.75,
        )
    )
    assert batch.candidates[0].novelty == 0.75


def test_candidate_default_reproducibility_from_policy():
    batch, result = extract(
        policy=CandidateExtractionPolicy(
            default_reproducibility=0.85,
        )
    )
    assert batch.candidates[0].reproducibility == 0.85


def test_extraction_order_invariant():
    observations = (
        observation(
            observation_id="OBS-1",
            strength=0.8,
        ),
        observation(
            observation_id="OBS-2",
            value=0.25,
            strength=0.9,
        ),
    )
    a_batch, a_result = extract(observations=observations)
    b_batch, b_result = extract(
        observations=tuple(reversed(observations))
    )
    assert a_batch.batch_sha256 == b_batch.batch_sha256
    assert a_result.extraction_sha256 == b_result.extraction_sha256


def test_source_order_invariant():
    s1 = source("A", "a" * 64)
    s2 = source("B", "b" * 64)
    observations = (
        observation(
            observation_id="OBS-A",
            artifact_sha256="a" * 64,
        ),
        observation(
            observation_id="OBS-B",
            metric_id="metric_b",
            artifact_sha256="b" * 64,
        ),
    )
    a_batch, a_result = extract(
        observations=observations,
        sources=(s1, s2),
    )
    b_batch, b_result = extract(
        observations=observations,
        sources=(s2, s1),
    )
    assert a_batch.batch_sha256 == b_batch.batch_sha256
    assert a_result.extraction_sha256 == b_result.extraction_sha256


def test_custom_batch_id_not_identity():
    extractor = ScientificDiscoveryCandidateExtractor()
    kwargs = dict(
        program_id="PROGRAM-M2",
        program_sha256="f" * 64,
        domain="prime-gap-geometry",
        source_artifacts=(source(),),
        observations=(observation(),),
    )
    a, _ = extractor.extract(**kwargs, batch_id="A")
    b, _ = extractor.extract(**kwargs, batch_id="B")
    assert a.batch_sha256 == b.batch_sha256


def test_custom_extraction_id_not_identity():
    extractor = ScientificDiscoveryCandidateExtractor()
    kwargs = dict(
        program_id="PROGRAM-M2",
        program_sha256="f" * 64,
        domain="prime-gap-geometry",
        source_artifacts=(source(),),
        observations=(observation(),),
    )
    _, a = extractor.extract(**kwargs, extraction_id="A")
    _, b = extractor.extract(**kwargs, extraction_id="B")
    assert a.extraction_sha256 == b.extraction_sha256


def test_missing_sources_rejected():
    with pytest.raises(ValidationError):
        extract(sources=())


def test_missing_observations_rejected():
    with pytest.raises(ValidationError):
        extract(observations=())


def test_duplicate_source_sha_rejected():
    s1 = source("A", "a" * 64)
    s2 = source("B", "a" * 64)
    with pytest.raises(ValidationError):
        extract(sources=(s1, s2))


def test_duplicate_observation_id_rejected():
    o1 = observation("SAME")
    o2 = replace(
        observation("SAME"),
        value=0.3,
    )
    with pytest.raises(ValidationError):
        extract(observations=(o1, o2))


def test_repeated_measurement_with_distinct_id_is_allowed():
    o1 = observation("O1")
    o2 = replace(o1, observation_id="O2")

    assert o1.observation_sha256 != o2.observation_sha256

    batch, result = extract(
        observations=(o1, o2)
    )

    assert len(batch.candidates) == 1
    assert len(batch.candidates[0].signals) == 2

    assert {
        item.signal_id
        for item in batch.candidates[0].signals
    } == {
        "O1",
        "O2",
    }


def test_exact_duplicate_observation_rejected():
    o1 = observation("O1")

    with pytest.raises(ValidationError):
        extract(
            observations=(o1, o1)
        )


def test_unknown_artifact_rejected():
    with pytest.raises(ValidationError):
        extract(
            observations=(
                observation(
                    artifact_sha256="b" * 64,
                ),
            )
        )


def test_bad_policy_type_rejected():
    with pytest.raises(ValidationError):
        extract(policy="bad")


def test_validate_extraction_inputs():
    validate_extraction_inputs(
        source_artifacts=(source(),),
        observations=(observation(),),
    )


def test_result_records_candidate_hash():
    batch, result = extract()
    assert (
        result.records[0].candidate_sha256
        == batch.candidates[0].candidate_sha256
    )


def test_result_records_observation_hash():
    obs = observation()
    batch, result = extract(observations=(obs,))
    assert result.records[0].observation_sha256s == (
        obs.observation_sha256,
    )


def test_result_batch_hash_bound():
    batch, result = extract()
    assert result.candidate_batch_sha256 == batch.batch_sha256


def test_extraction_to_dict_contains_sha():
    batch, result = extract()
    assert (
        result.to_dict()["extraction_sha256"]
        == result.extraction_sha256
    )
