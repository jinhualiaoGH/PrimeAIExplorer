from dataclasses import replace
import json

import pytest

from comparative_science import (
    CellMetricObservation,
    ComparativeStudyDefinition,
    ExperimentalMatrixBuilder,
    MetricDirection,
    ModelTargetRef,
    ReplicationPolicy,
    StudyInputRef,
    StudyMetricSpec,
)
from kernel.exceptions import ValidationError
from scientific_campaign import (
    AttemptStatus,
    AutomatedComparativeAnalysisPipeline,
    AutomatedExecutionCoordinator,
    CampaignExecutionPolicy,
    CampaignInputBinding,
    CampaignMaterializer,
    CampaignObservationAdapter,
    CampaignObservationBatch,
    CampaignTargetBinding,
    ComparativeAnalysisPolicy,
    DispatchResult,
    ExecutionBudget,
    FrozenJ7HypothesisEvidenceStage,
    ObservationMetricValue,
    ObservationAdaptationRecord,
    PublicationArtifact,
    ScientificCampaignDefinition,
    ScientificCampaignPlanner,
    ScientificCampaignResult,
    ScientificCampaignResultSynthesizer,
    ScientificPublicationBundle,
    StudyBinding,
    build_publication_bundle,
    result_json_bytes,
    result_markdown_text,
    state_from_execution_report,
    validate_k7_result_chain,
)


def study():
    return ComparativeStudyDefinition(
        study_id="STUDY-K7",
        title="K7 synthesis study",
        task_family="result_synthesis",
        targets=(
            ModelTargetRef(
                "target:a",
                "provider-a",
                "model-a",
            ),
            ModelTargetRef(
                "target:b",
                "provider-b",
                "model-b",
            ),
        ),
        inputs=(
            StudyInputRef(
                "input:a",
                "1",
                "dataset",
            ),
            StudyInputRef(
                "input:b",
                "1",
                "dataset",
            ),
        ),
        metrics=(
            StudyMetricSpec(
                "accuracy",
                MetricDirection.HIGHER_IS_BETTER,
            ),
            StudyMetricSpec(
                "latency",
                MetricDirection.LOWER_IS_BETTER,
            ),
        ),
        replication_policy=ReplicationPolicy(
            repetitions=1,
            minimum_successes=1,
        ),
    )


def campaign_for(s):
    return ScientificCampaignDefinition(
        campaign_id="CAMPAIGN-K7",
        title="K7 result synthesis",
        study=StudyBinding(
            s.study_id,
            s.study_sha256,
        ),
        inputs=(
            CampaignInputBinding(
                "input:a",
                "1",
                "dataset",
            ),
            CampaignInputBinding(
                "input:b",
                "1",
                "dataset",
            ),
        ),
        targets=(
            CampaignTargetBinding(
                "target:a",
                "provider-a",
                "model-a",
            ),
            CampaignTargetBinding(
                "target:b",
                "provider-b",
                "model-b",
            ),
        ),
        budget=ExecutionBudget(
            max_runs=10,
        ),
        execution_policy=CampaignExecutionPolicy(
            deterministic_order=False,
            concurrency=2,
        ),
    )


class SuccessDispatcher:
    def dispatch_wave(self, requests):
        return tuple(
            DispatchResult(
                node_id=request.node_id,
                run_id=request.run_id,
                attempt=request.attempt,
                status=AttemptStatus.SUCCEEDED,
                result_sha256="b" * 64,
            )
            for request in requests
        )


def stack():
    # K7 uses the proven J6/J7 comparative-science shape:
    # two targets x two repetitions x one declared metric.
    #
    # K1-K4 still provide real campaign / graph / state
    # provenance identities.  The K5-shaped observation batch
    # is constructed explicitly because frozen K5 does not yet
    # carry an explicit J2 repetition/cell binding.

    s = ComparativeStudyDefinition(
        study_id="STUDY-K7",
        title="K7 synthesis study",
        task_family="result_synthesis",
        targets=(
            ModelTargetRef(
                "target:a",
                "provider-a",
                "model-a",
            ),
            ModelTargetRef(
                "target:b",
                "provider-b",
                "model-b",
            ),
        ),
        inputs=(
            StudyInputRef(
                "dataset",
                "1",
                "dataset",
            ),
        ),
        metrics=(
            StudyMetricSpec(
                "accuracy",
                MetricDirection.HIGHER_IS_BETTER,
            ),
        ),
        replication_policy=ReplicationPolicy(
            repetitions=2,
            minimum_successes=1,
        ),
    )

    matrix = ExperimentalMatrixBuilder().build(s)

    c = ScientificCampaignDefinition(
        campaign_id="CAMPAIGN-K7",
        title="K7 result synthesis",
        study=StudyBinding(
            s.study_id,
            s.study_sha256,
        ),
        inputs=(
            CampaignInputBinding(
                "dataset",
                "1",
                "dataset",
            ),
        ),
        targets=(
            CampaignTargetBinding(
                "target:a",
                "provider-a",
                "model-a",
            ),
            CampaignTargetBinding(
                "target:b",
                "provider-b",
                "model-b",
            ),
        ),
        budget=ExecutionBudget(
            max_runs=10,
        ),
        execution_policy=CampaignExecutionPolicy(
            deterministic_order=False,
            concurrency=2,
        ),
    )

    plan = ScientificCampaignPlanner().build_plan(c)

    graph = CampaignMaterializer().materialize(
        campaign=c,
        plan=plan,
    )

    report = AutomatedExecutionCoordinator().execute(
        campaign=c,
        graph=graph,
        dispatcher=SuccessDispatcher(),
    )

    state = state_from_execution_report(
        report
    )

    graph_by_target = {
        node.target_id: node
        for node in graph.nodes
    }

    values = {
        "target:a": {
            1: 0.82,
            2: 0.86,
        },
        "target:b": {
            1: 0.72,
            2: 0.76,
        },
    }

    observations = []
    provenance = []

    for cell in matrix.cells:
        target_id = cell.target.target_id
        node = graph_by_target[target_id]
        value = values[target_id][cell.repetition]

        observation_id = (
            f"OBS-{cell.cell_id}-accuracy"
        )

        observations.append(
            CellMetricObservation(
                observation_id=observation_id,
                study_id=s.study_id,
                study_sha256=s.study_sha256,
                matrix_id=matrix.matrix_id,
                matrix_sha256=matrix.matrix_sha256,
                cell_id=cell.cell_id,
                target_id=target_id,
                metric_id="accuracy",
                value=value,
                repetition=cell.repetition,
                coordinate=cell.coordinate.to_dict(),
            )
        )

        provenance.append(
            ObservationAdaptationRecord(
                observation_id=observation_id,
                campaign_sha256=graph.campaign_sha256,
                graph_sha256=graph.graph_sha256,
                state_sha256=state.state_sha256,
                node_id=node.node_id,
                run_id=node.run_id,
                target_id=target_id,
                input_id="dataset",
                study_id=s.study_id,
                study_sha256=s.study_sha256,
                matrix_id=matrix.matrix_id,
                matrix_sha256=matrix.matrix_sha256,
                cell_id=cell.cell_id,
                repetition=cell.repetition,
                metric_id="accuracy",
                value=value,
                source_result_sha256="b" * 64,
                coordinate=cell.coordinate.to_dict(),
            )
        )

    batch = CampaignObservationBatch(
        study_id=s.study_id,
        study_sha256=s.study_sha256,
        matrix_id=matrix.matrix_id,
        matrix_sha256=matrix.matrix_sha256,
        campaign_sha256=graph.campaign_sha256,
        graph_sha256=graph.graph_sha256,
        state_sha256=state.state_sha256,
        observations=tuple(observations),
        provenance=tuple(provenance),
    )

    analysis = AutomatedComparativeAnalysisPipeline().run(
        study=s,
        matrix=matrix,
        observation_batch=batch,
        policy=ComparativeAnalysisPolicy(
            bootstrap_resamples=200,
        ),
        hypothesis_evidence_stage=(
            FrozenJ7HypothesisEvidenceStage()
        ),
    )

    result = ScientificCampaignResultSynthesizer().synthesize(
        campaign=c,
        graph=graph,
        state=state,
        observation_batch=batch,
        analysis_result=analysis,
    )

    return (
        s,
        matrix,
        c,
        graph,
        state,
        batch,
        analysis,
        result,
    )

def test_synthesize_result():
    *_, result = stack()
    assert isinstance(result, ScientificCampaignResult)


def test_result_sha():
    *_, result = stack()
    assert len(result.result_sha256) == 64


def test_result_complete():
    *_, result = stack()
    assert result.complete


def test_result_counts():
    *_, result = stack()
    assert result.node_count == 2
    assert result.successful_node_count == 2


def test_observation_count():
    *_, result = stack()
    assert result.observation_count == 4


def test_provenance_count():
    *_, result = stack()
    assert result.provenance_record_count == 4


def test_analysis_sha_preserved():
    *_, analysis, result = stack()
    assert result.analysis_pipeline_sha256 == analysis.pipeline_sha256


def test_j7_sha_preserved():
    *_, analysis, result = stack()
    assert (
        result.hypothesis_evidence_sha256
        ==
        analysis.hypothesis_evidence_sha256
    )


def test_validate_chain():
    s, matrix, c, graph, state, batch, analysis, result = stack()
    validate_k7_result_chain(
        campaign=c,
        graph=graph,
        state=state,
        observation_batch=batch,
        analysis_result=analysis,
    )


def test_campaign_sha_mismatch_rejected():
    s, matrix, c, graph, state, batch, analysis, result = stack()
    bad = replace(
        state,
        campaign_sha256="f" * 64,
    )
    with pytest.raises(ValidationError):
        validate_k7_result_chain(
            campaign=c,
            graph=graph,
            state=bad,
            observation_batch=batch,
            analysis_result=analysis,
        )


def test_graph_sha_mismatch_rejected():
    s, matrix, c, graph, state, batch, analysis, result = stack()
    bad = replace(
        batch,
        graph_sha256="f" * 64,
    )
    with pytest.raises(ValidationError):
        validate_k7_result_chain(
            campaign=c,
            graph=graph,
            state=state,
            observation_batch=bad,
            analysis_result=analysis,
        )


def test_analysis_state_sha_mismatch_rejected():
    s, matrix, c, graph, state, batch, analysis, result = stack()
    bad = replace(
        analysis,
        state_sha256="f" * 64,
    )
    with pytest.raises(ValidationError):
        validate_k7_result_chain(
            campaign=c,
            graph=graph,
            state=state,
            observation_batch=batch,
            analysis_result=bad,
        )


def test_analysis_study_id_mismatch_rejected():
    s, matrix, c, graph, state, batch, analysis, result = stack()
    bad = replace(
        analysis,
        study_id="OTHER",
    )
    with pytest.raises(ValidationError):
        validate_k7_result_chain(
            campaign=c,
            graph=graph,
            state=state,
            observation_batch=batch,
            analysis_result=bad,
        )


def test_analysis_matrix_sha_mismatch_rejected():
    s, matrix, c, graph, state, batch, analysis, result = stack()
    bad = replace(
        analysis,
        matrix_sha256="f" * 64,
    )
    with pytest.raises(ValidationError):
        validate_k7_result_chain(
            campaign=c,
            graph=graph,
            state=state,
            observation_batch=batch,
            analysis_result=bad,
        )


def test_result_identity_deterministic():
    *_, result_a = stack()
    *_, result_b = stack()
    assert result_a.result_sha256 == result_b.result_sha256


def test_result_to_dict():
    *_, result = stack()
    payload = result.to_dict()
    assert payload["schema_version"] == "k7.0"
    assert payload["result_sha256"] == result.result_sha256


def test_result_rejects_bad_status_total():
    *_, result = stack()
    with pytest.raises(ValidationError):
        replace(
            result,
            successful_node_count=3,
        )


def test_result_rejects_observation_provenance_count_mismatch():
    *_, result = stack()
    with pytest.raises(ValidationError):
        replace(
            result,
            provenance_record_count=7,
        )


def test_json_bytes():
    *_, result = stack()
    data = result_json_bytes(result)
    payload = json.loads(data.decode("utf-8"))
    assert payload["result_sha256"] == result.result_sha256


def test_json_deterministic():
    *_, result = stack()
    assert result_json_bytes(result) == result_json_bytes(result)


def test_markdown_contains_campaign():
    *_, result = stack()
    text = result_markdown_text(result)
    assert result.campaign_id in text


def test_markdown_contains_result_sha():
    *_, result = stack()
    text = result_markdown_text(result)
    assert result.result_sha256 in text


def test_markdown_contains_j7_sha():
    *_, result = stack()
    text = result_markdown_text(result)
    assert result.hypothesis_evidence_sha256 in text


def test_publication_artifact_sha():
    artifact = PublicationArtifact(
        "x.txt",
        "text/plain",
        b"abc",
    )
    assert len(artifact.sha256) == 64


def test_publication_bundle():
    *_, result = stack()
    bundle = build_publication_bundle(result)
    assert isinstance(
        bundle,
        ScientificPublicationBundle,
    )


def test_publication_bundle_has_two_artifacts():
    *_, result = stack()
    bundle = build_publication_bundle(result)
    assert len(bundle.artifacts) == 2


def test_publication_bundle_names():
    *_, result = stack()
    bundle = build_publication_bundle(result)
    assert {
        item.name
        for item in bundle.artifacts
    } == {
        "scientific_campaign_result.json",
        "scientific_campaign_result.md",
    }


def test_publication_bundle_sha():
    *_, result = stack()
    bundle = build_publication_bundle(result)
    assert len(bundle.bundle_sha256) == 64


def test_publication_bundle_deterministic():
    *_, result = stack()
    a = build_publication_bundle(result)
    b = build_publication_bundle(result)
    assert a.bundle_sha256 == b.bundle_sha256


def test_publication_bundle_result_sha():
    *_, result = stack()
    bundle = build_publication_bundle(result)
    assert bundle.result_sha256 == result.result_sha256


def test_artifact_order_canonical():
    a = PublicationArtifact(
        "b.txt",
        "text/plain",
        b"b",
    )
    b = PublicationArtifact(
        "a.txt",
        "text/plain",
        b"a",
    )
    bundle = ScientificPublicationBundle(
        result_sha256="a" * 64,
        artifacts=(a, b),
    )
    assert [
        item.name
        for item in bundle.artifacts
    ] == [
        "a.txt",
        "b.txt",
    ]


def test_duplicate_artifact_name_rejected():
    a = PublicationArtifact(
        "x.txt",
        "text/plain",
        b"a",
    )
    b = PublicationArtifact(
        "x.txt",
        "text/plain",
        b"b",
    )
    with pytest.raises(ValidationError):
        ScientificPublicationBundle(
            result_sha256="a" * 64,
            artifacts=(a, b),
        )


def test_synthesizer_requires_full_terminal_state():
    s, matrix, c, graph, state, batch, analysis, result = stack()
    partial = replace(
        state,
        outcomes=state.outcomes[:-1],
    )
    with pytest.raises(ValidationError):
        ScientificCampaignResultSynthesizer().synthesize(
            campaign=c,
            graph=graph,
            state=partial,
            observation_batch=batch,
            analysis_result=analysis,
        )


def test_result_preserves_k5_batch_sha():
    s, matrix, c, graph, state, batch, analysis, result = stack()
    assert (
        result.observation_batch_sha256
        ==
        analysis.observation_batch_sha256
    )


def test_result_preserves_all_j3_j6_report_shas():
    *_, analysis, result = stack()
    assert result.statistics_report_sha256 == analysis.statistics_report_sha256
    assert result.inference_report_sha256 == analysis.inference_report_sha256
    assert result.ranking_report_sha256 == analysis.ranking_report_sha256
    assert result.discovery_report_sha256 == analysis.discovery_report_sha256


def test_publication_json_references_result_sha():
    *_, result = stack()
    bundle = build_publication_bundle(result)
    artifact = next(
        item
        for item in bundle.artifacts
        if item.name.endswith(".json")
    )
    payload = json.loads(
        artifact.content.decode("utf-8")
    )
    assert payload["result_sha256"] == result.result_sha256


def test_publication_markdown_references_pipeline_sha():
    *_, result = stack()
    bundle = build_publication_bundle(result)
    artifact = next(
        item
        for item in bundle.artifacts
        if item.name.endswith(".md")
    )
    text = artifact.content.decode("utf-8")
    assert result.analysis_pipeline_sha256 in text


def test_result_sha_changes_when_pipeline_sha_changes():
    *_, result = stack()
    modified = replace(
        result,
        analysis_pipeline_sha256="f" * 64,
    )
    assert modified.result_sha256 != result.result_sha256


def test_result_sha_changes_when_observation_count_changes():
    *_, result = stack()
    modified = replace(
        result,
        observation_count=result.observation_count + 1,
        provenance_record_count=result.provenance_record_count + 1,
    )
    assert modified.result_sha256 != result.result_sha256
