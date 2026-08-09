from dataclasses import replace

import pytest

import scientific_campaign as sc
from kernel.exceptions import ValidationError
from scientific_campaign import (
    PHASE_K_REQUIRED_PUBLIC_SYMBOLS,
    PHASE_K_REQUIRED_TAGS,
    PhaseKArchitectureManifest,
    PhaseKIntegrationResult,
    PhaseKIntegrationRunner,
    build_phase_k_architecture_manifest,
    validate_k8_integration_chain,
    validate_phase_k_public_api,
)

from tests.test_phase_k7_scientific_campaign_result_synthesis import (
    stack as k7_stack,
)


def stack():
    (
        study,
        matrix,
        campaign,
        graph,
        state,
        batch,
        analysis,
        result,
    ) = k7_stack()

    integration = PhaseKIntegrationRunner().run(
        campaign=campaign,
        graph=graph,
        state=state,
        observation_batch=batch,
        analysis_result=analysis,
    )

    return (
        study,
        matrix,
        campaign,
        graph,
        state,
        batch,
        analysis,
        result,
        integration,
    )


def test_manifest():
    manifest = build_phase_k_architecture_manifest()
    assert isinstance(
        manifest,
        PhaseKArchitectureManifest,
    )


def test_manifest_sha():
    manifest = build_phase_k_architecture_manifest()
    assert len(manifest.manifest_sha256) == 64


def test_manifest_phase_tags():
    manifest = build_phase_k_architecture_manifest()
    assert set(manifest.phase_tags) == set(PHASE_K_REQUIRED_TAGS)


def test_manifest_public_symbols():
    manifest = build_phase_k_architecture_manifest()
    assert set(manifest.public_symbols) == set(
        PHASE_K_REQUIRED_PUBLIC_SYMBOLS
    )


def test_manifest_deterministic():
    assert (
        build_phase_k_architecture_manifest().manifest_sha256
        ==
        build_phase_k_architecture_manifest().manifest_sha256
    )


def test_manifest_order_invariant():
    a = PhaseKArchitectureManifest(
        "PrimeAIExplorer-Phase-K",
        "6.0.0",
        tuple(reversed(PHASE_K_REQUIRED_TAGS)),
        tuple(reversed(PHASE_K_REQUIRED_PUBLIC_SYMBOLS)),
    )
    b = build_phase_k_architecture_manifest()
    assert a.manifest_sha256 == b.manifest_sha256


def test_public_api():
    validate_phase_k_public_api(sc)


def test_public_api_missing_rejected():
    class Empty:
        pass

    with pytest.raises(ValidationError):
        validate_phase_k_public_api(Empty())


def test_runner():
    *_, integration = stack()
    assert isinstance(
        integration,
        PhaseKIntegrationResult,
    )


def test_integration_sha():
    *_, integration = stack()
    assert len(integration.integration_sha256) == 64


def test_integration_deterministic():
    *_, a = stack()
    *_, b = stack()
    assert a.integration_sha256 == b.integration_sha256


def test_integration_to_dict():
    *_, integration = stack()
    assert (
        integration.to_dict()["integration_sha256"]
        == integration.integration_sha256
    )


def test_campaign_sha_preserved():
    *_, result, integration = stack()
    assert integration.campaign_sha256 == result.campaign_sha256


def test_graph_sha_preserved():
    *_, result, integration = stack()
    assert integration.graph_sha256 == result.graph_sha256


def test_state_sha_preserved():
    *_, result, integration = stack()
    assert integration.state_sha256 == result.state_sha256


def test_observation_sha_preserved():
    *_, result, integration = stack()
    assert (
        integration.observation_batch_sha256
        ==
        result.observation_batch_sha256
    )


def test_analysis_sha_preserved():
    *_, result, integration = stack()
    assert (
        integration.analysis_pipeline_sha256
        ==
        result.analysis_pipeline_sha256
    )


def test_result_sha_preserved():
    *_, result, integration = stack()
    assert (
        integration.scientific_result_sha256
        ==
        result.result_sha256
    )


def test_publication_artifacts_present():
    *_, integration = stack()
    assert {
        name
        for name, _ in integration.publication_artifact_shas
    } == {
        "scientific_campaign_result.json",
        "scientific_campaign_result.md",
    }


def test_publication_artifact_shas_valid():
    *_, integration = stack()
    assert all(
        len(digest) == 64
        for _, digest in integration.publication_artifact_shas
    )


def test_publication_artifact_order_canonical():
    *_, integration = stack()
    names = [
        name
        for name, _ in integration.publication_artifact_shas
    ]
    assert names == sorted(names)


def test_validate_chain():
    (
        study,
        matrix,
        campaign,
        graph,
        state,
        batch,
        analysis,
        result,
        integration,
    ) = stack()

    validate_k8_integration_chain(
        campaign=campaign,
        graph=graph,
        state=state,
        observation_batch=batch,
        analysis_result=analysis,
        scientific_result=result,
    )


def test_bad_k7_pipeline_sha_rejected():
    (
        study,
        matrix,
        campaign,
        graph,
        state,
        batch,
        analysis,
        result,
        integration,
    ) = stack()

    bad = replace(
        result,
        analysis_pipeline_sha256="f" * 64,
    )

    with pytest.raises(ValidationError):
        validate_k8_integration_chain(
            campaign=campaign,
            graph=graph,
            state=state,
            observation_batch=batch,
            analysis_result=analysis,
            scientific_result=bad,
        )


def test_bad_k7_graph_sha_rejected():
    (
        study,
        matrix,
        campaign,
        graph,
        state,
        batch,
        analysis,
        result,
        integration,
    ) = stack()

    bad = replace(
        result,
        graph_sha256="f" * 64,
    )

    with pytest.raises(ValidationError):
        validate_k8_integration_chain(
            campaign=campaign,
            graph=graph,
            state=state,
            observation_batch=batch,
            analysis_result=analysis,
            scientific_result=bad,
        )


def test_bad_k6_state_sha_rejected():
    (
        study,
        matrix,
        campaign,
        graph,
        state,
        batch,
        analysis,
        result,
        integration,
    ) = stack()

    bad = replace(
        analysis,
        state_sha256="f" * 64,
    )

    with pytest.raises(ValidationError):
        validate_k8_integration_chain(
            campaign=campaign,
            graph=graph,
            state=state,
            observation_batch=batch,
            analysis_result=bad,
            scientific_result=result,
        )


def test_bad_k5_campaign_sha_rejected():
    (
        study,
        matrix,
        campaign,
        graph,
        state,
        batch,
        analysis,
        result,
        integration,
    ) = stack()

    bad = replace(
        batch,
        campaign_sha256="f" * 64,
    )

    with pytest.raises(ValidationError):
        validate_k8_integration_chain(
            campaign=campaign,
            graph=graph,
            state=state,
            observation_batch=bad,
            analysis_result=analysis,
            scientific_result=result,
        )


def test_bad_k4_graph_sha_rejected():
    (
        study,
        matrix,
        campaign,
        graph,
        state,
        batch,
        analysis,
        result,
        integration,
    ) = stack()

    bad = replace(
        state,
        graph_sha256="f" * 64,
    )

    with pytest.raises(ValidationError):
        validate_k8_integration_chain(
            campaign=campaign,
            graph=graph,
            state=bad,
            observation_batch=batch,
            analysis_result=analysis,
            scientific_result=result,
        )


def test_integration_result_rejects_bad_sha():
    *_, integration = stack()
    with pytest.raises(ValidationError):
        replace(
            integration,
            campaign_sha256="bad",
        )


def test_integration_result_rejects_duplicate_artifact_names():
    *_, integration = stack()
    digest = "a" * 64
    with pytest.raises(ValidationError):
        replace(
            integration,
            publication_artifact_shas=(
                ("x", digest),
                ("x", digest),
            ),
        )


def test_integration_result_requires_artifacts():
    *_, integration = stack()
    with pytest.raises(ValidationError):
        replace(
            integration,
            publication_artifact_shas=(),
        )


def test_manifest_requires_tags():
    with pytest.raises(ValidationError):
        PhaseKArchitectureManifest(
            "PrimeAIExplorer-Phase-K",
            "6.0.0",
            (),
            ("x",),
        )


def test_manifest_requires_symbols():
    with pytest.raises(ValidationError):
        PhaseKArchitectureManifest(
            "PrimeAIExplorer-Phase-K",
            "6.0.0",
            ("tag",),
            (),
        )


def test_manifest_to_dict():
    manifest = build_phase_k_architecture_manifest()
    assert (
        manifest.to_dict()["manifest_sha256"]
        == manifest.manifest_sha256
    )


def test_k1_through_k7_tags_present():
    assert all(
        f"v6.0.0-phase-k{i}" in PHASE_K_REQUIRED_TAGS
        for i in range(1, 8)
    )


def test_k8_tag_declared():
    assert "v6.0.0-phase-k8" in PHASE_K_REQUIRED_TAGS


def test_k_complete_not_phase_component():
    assert "v6.0.0-phase-k-complete" not in PHASE_K_REQUIRED_TAGS


def test_runner_rejects_bad_campaign():
    (
        study,
        matrix,
        campaign,
        graph,
        state,
        batch,
        analysis,
        result,
        integration,
    ) = stack()

    with pytest.raises(ValidationError):
        PhaseKIntegrationRunner().run(
            campaign="bad",
            graph=graph,
            state=state,
            observation_batch=batch,
            analysis_result=analysis,
        )


def test_runner_rejects_bad_analysis():
    (
        study,
        matrix,
        campaign,
        graph,
        state,
        batch,
        analysis,
        result,
        integration,
    ) = stack()

    with pytest.raises(ValidationError):
        PhaseKIntegrationRunner().run(
            campaign=campaign,
            graph=graph,
            state=state,
            observation_batch=batch,
            analysis_result="bad",
        )


def test_integration_changes_if_artifact_changes():
    *_, integration = stack()
    modified = replace(
        integration,
        publication_artifact_shas=(
            (
                integration.publication_artifact_shas[0][0],
                "f" * 64,
            ),
            integration.publication_artifact_shas[1],
        ),
    )
    assert (
        modified.integration_sha256
        != integration.integration_sha256
    )


def test_integration_changes_if_manifest_changes():
    *_, integration = stack()
    modified = replace(
        integration,
        architecture_manifest_sha256="f" * 64,
    )
    assert (
        modified.integration_sha256
        != integration.integration_sha256
    )
