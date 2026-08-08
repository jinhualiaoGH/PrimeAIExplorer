from dataclasses import replace
from pathlib import Path

import pytest

from comparative_science import (
    BehavioralDiscoveryEngine,
    BehavioralRankingEngine,
    CellMetricObservation,
    ComparativeScienceObservatory,
    ComparativeStatisticsEngine,
    ComparativeStudyDefinition,
    DiscoveryPolicy,
    ExperimentalMatrixBuilder,
    MetricDirection,
    ModelTargetRef,
    PhaseJArchitectureContract,
    PhaseJWorkflowValidator,
    ReplicationPolicy,
    ScientificHypothesisEngine,
    StatisticalInferenceEngine,
    StudyAxis,
    StudyInputRef,
    StudyMetricSpec,
    build_phase_j_freeze_manifest,
    export_snapshot_json,
    snapshot_json_bytes,
)
from kernel.exceptions import ValidationError


def build_stack():
    study = ComparativeStudyDefinition(
        study_id="STUDY-J8",
        title="J8 integrated observatory",
        task_family="comparative_science",
        targets=(
            ModelTargetRef("a", "p", "a"),
            ModelTargetRef("b", "p", "b"),
            ModelTargetRef("c", "p", "c"),
        ),
        inputs=(
            StudyInputRef("dataset", "1", "dataset"),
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
        axes=(
            StudyAxis(
                "window_size",
                (4, 8, 16),
                ordered=True,
            ),
        ),
        replication_policy=ReplicationPolicy(
            repetitions=2,
            minimum_successes=1,
        ),
    )

    matrix = ExperimentalMatrixBuilder().build(study)

    values = {
        ("a", 4, 1, "accuracy"): 0.80,
        ("a", 4, 2, "accuracy"): 0.82,
        ("a", 8, 1, "accuracy"): 0.83,
        ("a", 8, 2, "accuracy"): 0.85,
        ("a", 16, 1, "accuracy"): 0.96,
        ("a", 16, 2, "accuracy"): 0.98,

        ("b", 4, 1, "accuracy"): 0.79,
        ("b", 4, 2, "accuracy"): 0.81,
        ("b", 8, 1, "accuracy"): 0.82,
        ("b", 8, 2, "accuracy"): 0.84,
        ("b", 16, 1, "accuracy"): 0.94,
        ("b", 16, 2, "accuracy"): 0.96,

        ("c", 4, 1, "accuracy"): 0.60,
        ("c", 4, 2, "accuracy"): 0.62,
        ("c", 8, 1, "accuracy"): 0.61,
        ("c", 8, 2, "accuracy"): 0.63,
        ("c", 16, 1, "accuracy"): 0.62,
        ("c", 16, 2, "accuracy"): 0.64,

        ("a", 4, 1, "latency"): 2.0,
        ("a", 4, 2, "latency"): 2.1,
        ("a", 8, 1, "latency"): 2.1,
        ("a", 8, 2, "latency"): 2.2,
        ("a", 16, 1, "latency"): 3.2,
        ("a", 16, 2, "latency"): 3.3,

        ("b", 4, 1, "latency"): 1.9,
        ("b", 4, 2, "latency"): 2.0,
        ("b", 8, 1, "latency"): 2.0,
        ("b", 8, 2, "latency"): 2.1,
        ("b", 16, 1, "latency"): 3.0,
        ("b", 16, 2, "latency"): 3.1,

        ("c", 4, 1, "latency"): 0.9,
        ("c", 4, 2, "latency"): 1.0,
        ("c", 8, 1, "latency"): 0.95,
        ("c", 8, 2, "latency"): 1.05,
        ("c", 16, 1, "latency"): 1.0,
        ("c", 16, 2, "latency"): 1.1,
    }

    observations = []

    for cell in matrix.cells:
        window = cell.coordinate.to_dict()["window_size"]

        for metric_id in ("accuracy", "latency"):
            observations.append(
                CellMetricObservation(
                    observation_id=f"O-{cell.cell_id}-{metric_id}",
                    study_id=study.study_id,
                    study_sha256=study.study_sha256,
                    matrix_id=matrix.matrix_id,
                    matrix_sha256=matrix.matrix_sha256,
                    cell_id=cell.cell_id,
                    target_id=cell.target.target_id,
                    metric_id=metric_id,
                    value=values[
                        (
                            cell.target.target_id,
                            window,
                            cell.repetition,
                            metric_id,
                        )
                    ],
                    repetition=cell.repetition,
                    coordinate=cell.coordinate.to_dict(),
                )
            )

    observations = tuple(observations)

    stats = ComparativeStatisticsEngine().build_report(
        study=study,
        matrix=matrix,
        observations=observations,
    )

    inference = StatisticalInferenceEngine().build_report(
        study=study,
        matrix=matrix,
        observations=observations,
        bootstrap_resamples=200,
    )

    ranking = BehavioralRankingEngine().build_report(
        study=study,
        statistics_report=stats,
        inference_report=inference,
    )

    discovery = BehavioralDiscoveryEngine().build_report(
        study=study,
        matrix=matrix,
        observations=observations,
        statistics_report=stats,
        ranking_report=ranking,
        policy=DiscoveryPolicy(
            cluster_distance_threshold=1.5,
            anomaly_z_threshold=1.0,
            regime_change_threshold=0.8,
            primary_axis_id="window_size",
        ),
    )

    evidence = ScientificHypothesisEngine().build_report(
        discovery_report=discovery,
        ranking_report=ranking,
        inference_report=inference,
    )

    architecture = PhaseJArchitectureContract()

    workflow = PhaseJWorkflowValidator().validate(
        study=study,
        matrix=matrix,
        statistics_report=stats,
        inference_report=inference,
        ranking_report=ranking,
        discovery_report=discovery,
        evidence_report=evidence,
        architecture=architecture,
    )

    snapshot = ComparativeScienceObservatory().build_snapshot(
        workflow=workflow,
        architecture=architecture,
        statistics_report=stats,
        inference_report=inference,
        ranking_report=ranking,
        discovery_report=discovery,
        evidence_report=evidence,
    )

    return {
        "study": study,
        "matrix": matrix,
        "observations": observations,
        "stats": stats,
        "inference": inference,
        "ranking": ranking,
        "discovery": discovery,
        "evidence": evidence,
        "architecture": architecture,
        "workflow": workflow,
        "snapshot": snapshot,
    }


def test_architecture_contract():
    architecture = PhaseJArchitectureContract()
    assert architecture.phase_sequence[0] == "J1"
    assert architecture.phase_sequence[-1] == "J8"


def test_architecture_version():
    assert PhaseJArchitectureContract().architecture_version == "5.0.0"


def test_architecture_sha():
    assert len(PhaseJArchitectureContract().architecture_sha256) == 64


def test_architecture_bad_sequence_rejected():
    with pytest.raises(ValidationError):
        PhaseJArchitectureContract(
            phase_sequence=("J1", "J2"),
            scientific_layers=("a", "b"),
        )


def test_workflow_validates():
    stack = build_stack()
    assert len(stack["workflow"].workflow_sha256) == 64


def test_workflow_records_study():
    stack = build_stack()
    assert stack["workflow"].study_sha256 == stack["study"].study_sha256


def test_workflow_records_matrix():
    stack = build_stack()
    assert stack["workflow"].matrix_sha256 == stack["matrix"].matrix_sha256


def test_workflow_records_statistics():
    stack = build_stack()
    assert (
        stack["workflow"].statistics_report_sha256
        == stack["stats"].report_sha256
    )


def test_workflow_records_inference():
    stack = build_stack()
    assert (
        stack["workflow"].inference_report_sha256
        == stack["inference"].report_sha256
    )


def test_workflow_records_ranking():
    stack = build_stack()
    assert (
        stack["workflow"].ranking_report_sha256
        == stack["ranking"].report_sha256
    )


def test_workflow_records_discovery():
    stack = build_stack()
    assert (
        stack["workflow"].discovery_report_sha256
        == stack["discovery"].report_sha256
    )


def test_workflow_records_evidence():
    stack = build_stack()
    assert (
        stack["workflow"].evidence_report_sha256
        == stack["evidence"].report_sha256
    )


def test_workflow_j2_j1_mismatch_rejected():
    stack = build_stack()
    bad = replace(
        stack["matrix"],
        study_sha256="f" * 64,
    )
    with pytest.raises(ValidationError):
        PhaseJWorkflowValidator().validate(
            study=stack["study"],
            matrix=bad,
            statistics_report=stack["stats"],
            inference_report=stack["inference"],
            ranking_report=stack["ranking"],
            discovery_report=stack["discovery"],
            evidence_report=stack["evidence"],
        )


def test_workflow_j3_j2_mismatch_rejected():
    stack = build_stack()
    bad = replace(
        stack["stats"],
        matrix_sha256="f" * 64,
    )
    with pytest.raises(ValidationError):
        PhaseJWorkflowValidator().validate(
            study=stack["study"],
            matrix=stack["matrix"],
            statistics_report=bad,
            inference_report=stack["inference"],
            ranking_report=stack["ranking"],
            discovery_report=stack["discovery"],
            evidence_report=stack["evidence"],
        )


def test_workflow_j5_j3_mismatch_rejected():
    stack = build_stack()
    bad = replace(
        stack["ranking"],
        statistics_report_sha256="f" * 64,
    )
    with pytest.raises(ValidationError):
        PhaseJWorkflowValidator().validate(
            study=stack["study"],
            matrix=stack["matrix"],
            statistics_report=stack["stats"],
            inference_report=stack["inference"],
            ranking_report=bad,
            discovery_report=stack["discovery"],
            evidence_report=stack["evidence"],
        )


def test_workflow_j6_j5_mismatch_rejected():
    stack = build_stack()
    bad = replace(
        stack["discovery"],
        ranking_report_sha256="f" * 64,
    )
    with pytest.raises(ValidationError):
        PhaseJWorkflowValidator().validate(
            study=stack["study"],
            matrix=stack["matrix"],
            statistics_report=stack["stats"],
            inference_report=stack["inference"],
            ranking_report=stack["ranking"],
            discovery_report=bad,
            evidence_report=stack["evidence"],
        )


def test_workflow_j7_j6_mismatch_rejected():
    stack = build_stack()
    bad = replace(
        stack["evidence"],
        discovery_report_sha256="f" * 64,
    )
    with pytest.raises(ValidationError):
        PhaseJWorkflowValidator().validate(
            study=stack["study"],
            matrix=stack["matrix"],
            statistics_report=stack["stats"],
            inference_report=stack["inference"],
            ranking_report=stack["ranking"],
            discovery_report=stack["discovery"],
            evidence_report=bad,
        )


def test_workflow_deterministic():
    a = build_stack()["workflow"]
    b = build_stack()["workflow"]
    assert a.workflow_sha256 == b.workflow_sha256


def test_snapshot_builds():
    snapshot = build_stack()["snapshot"]
    assert snapshot.target_count == 3


def test_snapshot_metric_count():
    snapshot = build_stack()["snapshot"]
    assert snapshot.metric_count == 6


def test_snapshot_ranking_count():
    snapshot = build_stack()["snapshot"]
    assert snapshot.ranking_count == 2


def test_snapshot_cluster_count_positive():
    snapshot = build_stack()["snapshot"]
    assert snapshot.cluster_count >= 1


def test_snapshot_hypothesis_count_nonnegative():
    snapshot = build_stack()["snapshot"]
    assert snapshot.hypothesis_count >= 0


def test_snapshot_sha():
    assert len(build_stack()["snapshot"].snapshot_sha256) == 64


def test_snapshot_id_stable():
    a = build_stack()["snapshot"]
    b = build_stack()["snapshot"]
    assert a.snapshot_id == b.snapshot_id


def test_snapshot_sha_stable():
    a = build_stack()["snapshot"]
    b = build_stack()["snapshot"]
    assert a.snapshot_sha256 == b.snapshot_sha256


def test_snapshot_custom_id():
    stack = build_stack()
    snapshot = ComparativeScienceObservatory().build_snapshot(
        workflow=stack["workflow"],
        architecture=stack["architecture"],
        statistics_report=stack["stats"],
        inference_report=stack["inference"],
        ranking_report=stack["ranking"],
        discovery_report=stack["discovery"],
        evidence_report=stack["evidence"],
        snapshot_id="CUSTOM",
    )
    assert snapshot.snapshot_id == "CUSTOM"


def test_snapshot_custom_id_does_not_change_sha():
    stack = build_stack()
    default = stack["snapshot"]
    custom = replace(default, snapshot_id="CUSTOM")
    assert default.snapshot_sha256 == custom.snapshot_sha256


def test_snapshot_json_deterministic():
    stack = build_stack()
    a = snapshot_json_bytes(stack["snapshot"])
    b = snapshot_json_bytes(stack["snapshot"])
    assert a == b


def test_snapshot_json_ends_newline():
    assert snapshot_json_bytes(build_stack()["snapshot"]).endswith(b"\n")


def test_export_snapshot(tmp_path):
    stack = build_stack()
    path = export_snapshot_json(
        stack["snapshot"],
        tmp_path / "j8.json",
    )
    assert path.exists()


def test_export_snapshot_exact_bytes(tmp_path):
    stack = build_stack()
    path = export_snapshot_json(
        stack["snapshot"],
        tmp_path / "j8.json",
    )
    assert path.read_bytes() == snapshot_json_bytes(stack["snapshot"])


def test_freeze_manifest_builds():
    stack = build_stack()
    manifest = build_phase_j_freeze_manifest(
        architecture=stack["architecture"],
        snapshot=stack["snapshot"],
    )
    assert manifest.release_name == "PrimeAIExplorer Phase J"


def test_freeze_manifest_tags():
    stack = build_stack()
    manifest = build_phase_j_freeze_manifest(
        architecture=stack["architecture"],
        snapshot=stack["snapshot"],
    )
    assert manifest.phase_tags == tuple(
        f"v5.0.0-phase-j{i}"
        for i in range(1, 9)
    )


def test_freeze_manifest_sha():
    stack = build_stack()
    manifest = build_phase_j_freeze_manifest(
        architecture=stack["architecture"],
        snapshot=stack["snapshot"],
    )
    assert len(manifest.freeze_sha256) == 64


def test_freeze_manifest_deterministic():
    a = build_stack()
    b = build_stack()
    ma = build_phase_j_freeze_manifest(
        architecture=a["architecture"],
        snapshot=a["snapshot"],
    )
    mb = build_phase_j_freeze_manifest(
        architecture=b["architecture"],
        snapshot=b["snapshot"],
    )
    assert ma.freeze_sha256 == mb.freeze_sha256


def test_permutation_invariance_end_to_end():
    a = build_stack()

    study = a["study"]
    matrix = a["matrix"]
    observations = tuple(reversed(a["observations"]))

    stats = ComparativeStatisticsEngine().build_report(
        study=study,
        matrix=matrix,
        observations=observations,
    )
    inference = StatisticalInferenceEngine().build_report(
        study=study,
        matrix=matrix,
        observations=observations,
        bootstrap_resamples=200,
    )
    ranking = BehavioralRankingEngine().build_report(
        study=study,
        statistics_report=stats,
        inference_report=inference,
    )
    discovery = BehavioralDiscoveryEngine().build_report(
        study=study,
        matrix=matrix,
        observations=observations,
        statistics_report=stats,
        ranking_report=ranking,
        policy=DiscoveryPolicy(
            cluster_distance_threshold=1.5,
            anomaly_z_threshold=1.0,
            regime_change_threshold=0.8,
            primary_axis_id="window_size",
        ),
    )
    evidence = ScientificHypothesisEngine().build_report(
        discovery_report=discovery,
        ranking_report=ranking,
        inference_report=inference,
    )
    architecture = PhaseJArchitectureContract()
    workflow = PhaseJWorkflowValidator().validate(
        study=study,
        matrix=matrix,
        statistics_report=stats,
        inference_report=inference,
        ranking_report=ranking,
        discovery_report=discovery,
        evidence_report=evidence,
        architecture=architecture,
    )
    snapshot = ComparativeScienceObservatory().build_snapshot(
        workflow=workflow,
        architecture=architecture,
        statistics_report=stats,
        inference_report=inference,
        ranking_report=ranking,
        discovery_report=discovery,
        evidence_report=evidence,
    )

    assert a["stats"].report_sha256 == stats.report_sha256
    assert a["inference"].report_sha256 == inference.report_sha256
    assert a["ranking"].report_sha256 == ranking.report_sha256
    assert a["discovery"].report_sha256 == discovery.report_sha256
    assert a["evidence"].report_sha256 == evidence.report_sha256
    assert a["workflow"].workflow_sha256 == workflow.workflow_sha256
    assert a["snapshot"].snapshot_sha256 == snapshot.snapshot_sha256


def test_workflow_without_inference_supported():
    stack = build_stack()

    ranking = BehavioralRankingEngine().build_report(
        study=stack["study"],
        statistics_report=stack["stats"],
        inference_report=None,
    )

    discovery = BehavioralDiscoveryEngine().build_report(
        study=stack["study"],
        matrix=stack["matrix"],
        observations=stack["observations"],
        statistics_report=stack["stats"],
        ranking_report=ranking,
        policy=DiscoveryPolicy(
            primary_axis_id="window_size",
        ),
    )

    evidence = ScientificHypothesisEngine().build_report(
        discovery_report=discovery,
        ranking_report=ranking,
        inference_report=None,
    )

    workflow = PhaseJWorkflowValidator().validate(
        study=stack["study"],
        matrix=stack["matrix"],
        statistics_report=stack["stats"],
        inference_report=None,
        ranking_report=ranking,
        discovery_report=discovery,
        evidence_report=evidence,
    )

    assert workflow.inference_report_sha256 is None


def test_observatory_without_inference_supported():
    stack = build_stack()

    ranking = BehavioralRankingEngine().build_report(
        study=stack["study"],
        statistics_report=stack["stats"],
    )

    discovery = BehavioralDiscoveryEngine().build_report(
        study=stack["study"],
        matrix=stack["matrix"],
        observations=stack["observations"],
        statistics_report=stack["stats"],
        ranking_report=ranking,
    )

    evidence = ScientificHypothesisEngine().build_report(
        discovery_report=discovery,
        ranking_report=ranking,
    )

    architecture = PhaseJArchitectureContract()

    workflow = PhaseJWorkflowValidator().validate(
        study=stack["study"],
        matrix=stack["matrix"],
        statistics_report=stack["stats"],
        ranking_report=ranking,
        discovery_report=discovery,
        evidence_report=evidence,
        architecture=architecture,
    )

    snapshot = ComparativeScienceObservatory().build_snapshot(
        workflow=workflow,
        architecture=architecture,
        statistics_report=stack["stats"],
        ranking_report=ranking,
        discovery_report=discovery,
        evidence_report=evidence,
    )

    assert snapshot.inference_report_sha256 is None
