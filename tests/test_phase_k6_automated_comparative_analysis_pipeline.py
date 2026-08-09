from dataclasses import replace
import pytest
from comparative_science import CellMetricObservation,ComparativeStudyDefinition,ExperimentalMatrixBuilder,MetricDirection,ModelTargetRef,ReplicationPolicy,StudyInputRef,StudyMetricSpec
from kernel.exceptions import ValidationError
from scientific_campaign import AutomatedComparativeAnalysisPipeline,CallableHypothesisEvidenceStage,CampaignObservationBatch,ComparativeAnalysisPolicy,HypothesisEvidenceStageResult,ObservationAdaptationRecord,sha256_json,validate_k6_input_provenance,validate_k6_report_chain

def build_stack():
    s=ComparativeStudyDefinition(study_id='STUDY-K6',title='K6',task_family='comparative_analysis',targets=(ModelTargetRef('target:a','provider-a','model-a'),ModelTargetRef('target:b','provider-b','model-b')),inputs=(StudyInputRef('dataset','1','dataset'),),metrics=(StudyMetricSpec('accuracy',MetricDirection.HIGHER_IS_BETTER),),replication_policy=ReplicationPolicy(repetitions=2,minimum_successes=1))
    matrix=ExperimentalMatrixBuilder().build(s); obs=[]; prov=[]; values={'target:a':(0.82,0.86),'target:b':(0.72,0.76)}
    for cell in matrix.cells:
        value=values[cell.target.target_id][cell.repetition-1]; oid=f'OBS-{cell.cell_id}-accuracy'
        obs.append(CellMetricObservation(observation_id=oid,study_id=s.study_id,study_sha256=s.study_sha256,matrix_id=matrix.matrix_id,matrix_sha256=matrix.matrix_sha256,cell_id=cell.cell_id,target_id=cell.target.target_id,metric_id='accuracy',value=value,repetition=cell.repetition,coordinate=cell.coordinate.to_dict()))
        prov.append(ObservationAdaptationRecord(observation_id=oid,campaign_sha256='a'*64,graph_sha256='b'*64,state_sha256='c'*64,node_id=f'NODE-{cell.cell_id}',run_id=f'RUN-{cell.cell_id}',target_id=cell.target.target_id,input_id='dataset',study_id=s.study_id,study_sha256=s.study_sha256,matrix_id=matrix.matrix_id,matrix_sha256=matrix.matrix_sha256,cell_id=cell.cell_id,repetition=cell.repetition,metric_id='accuracy',value=value,source_result_sha256='d'*64,coordinate=cell.coordinate.to_dict()))
    batch=CampaignObservationBatch(study_id=s.study_id,study_sha256=s.study_sha256,matrix_id=matrix.matrix_id,matrix_sha256=matrix.matrix_sha256,campaign_sha256='a'*64,graph_sha256='b'*64,state_sha256='c'*64,observations=tuple(obs),provenance=tuple(prov))
    return s,matrix,batch

def stage():
    return CallableHypothesisEvidenceStage(lambda **kw: HypothesisEvidenceStageResult(report_sha256=sha256_json({'s':kw['statistics_report'].report_sha256,'i':kw['inference_report'].report_sha256,'r':kw['ranking_report'].report_sha256,'d':kw['discovery_report'].report_sha256})))

def run():
    s,m,b=build_stack(); return s,m,b,AutomatedComparativeAnalysisPipeline().run(study=s,matrix=m,observation_batch=b,policy=ComparativeAnalysisPolicy(bootstrap_resamples=200),hypothesis_evidence_stage=stage())

def test_policy_defaults(): assert ComparativeAnalysisPolicy().bootstrap_resamples==500
def test_policy_rejects_zero():
    with pytest.raises(ValidationError): ComparativeAnalysisPolicy(bootstrap_resamples=0)
def test_stage_sha(): assert HypothesisEvidenceStageResult('a'*64).report_sha256=='a'*64
def test_stage_bad_sha():
    with pytest.raises(ValidationError): HypothesisEvidenceStageResult('bad')
def test_callable_stage_bad():
    with pytest.raises(ValidationError): CallableHypothesisEvidenceStage(None)
def test_input_provenance():
    s,m,b=build_stack(); validate_k6_input_provenance(study=s,matrix=m,observation_batch=b)
def test_study_id_mismatch():
    s,m,b=build_stack();
    with pytest.raises(ValidationError): validate_k6_input_provenance(study=s,matrix=m,observation_batch=replace(b,study_id='OTHER'))
def test_study_sha_mismatch():
    s,m,b=build_stack();
    with pytest.raises(ValidationError): validate_k6_input_provenance(study=s,matrix=m,observation_batch=replace(b,study_sha256='f'*64))
def test_matrix_id_mismatch():
    s,m,b=build_stack();
    with pytest.raises(ValidationError): validate_k6_input_provenance(study=s,matrix=m,observation_batch=replace(b,matrix_id='OTHER'))
def test_matrix_sha_mismatch():
    s,m,b=build_stack();
    with pytest.raises(ValidationError): validate_k6_input_provenance(study=s,matrix=m,observation_batch=replace(b,matrix_sha256='f'*64))
def test_pipeline_runs(): assert len(run()[3].pipeline_sha256)==64
def test_stats_sha(): assert len(run()[3].statistics_report_sha256)==64
def test_inference_sha(): assert len(run()[3].inference_report_sha256)==64
def test_ranking_sha(): assert len(run()[3].ranking_report_sha256)==64
def test_discovery_sha(): assert len(run()[3].discovery_report_sha256)==64
def test_evidence_sha(): assert len(run()[3].hypothesis_evidence_sha256)==64
def test_preserve_campaign():
    _,_,b,r=run(); assert r.campaign_sha256==b.campaign_sha256
def test_preserve_graph():
    _,_,b,r=run(); assert r.graph_sha256==b.graph_sha256
def test_preserve_state():
    _,_,b,r=run(); assert r.state_sha256==b.state_sha256
def test_preserve_batch():
    _,_,b,r=run(); assert r.observation_batch_sha256==b.batch_sha256
def test_requires_stage():
    s,m,b=build_stack();
    with pytest.raises(ValidationError): AutomatedComparativeAnalysisPipeline().run(study=s,matrix=m,observation_batch=b,policy=ComparativeAnalysisPolicy(bootstrap_resamples=100))
def test_j6_only_opt_in():
    s,m,b=build_stack(); r=AutomatedComparativeAnalysisPipeline().run(study=s,matrix=m,observation_batch=b,policy=ComparativeAnalysisPolicy(bootstrap_resamples=100,require_hypothesis_evidence_stage=False)); assert r.hypothesis_evidence is None
def test_repeat_deterministic(): assert run()[3].pipeline_sha256==run()[3].pipeline_sha256
def test_observation_order_invariant():
    s,m,b=build_stack(); rb=replace(b,observations=tuple(reversed(b.observations)),provenance=tuple(reversed(b.provenance))); p=ComparativeAnalysisPolicy(bootstrap_resamples=200); e=AutomatedComparativeAnalysisPipeline(); a=e.run(study=s,matrix=m,observation_batch=b,policy=p,hypothesis_evidence_stage=stage()); z=e.run(study=s,matrix=m,observation_batch=rb,policy=p,hypothesis_evidence_stage=stage()); assert a.pipeline_sha256==z.pipeline_sha256
def test_report_chain():
    *_,r=run(); validate_k6_report_chain(statistics_report=r.statistics_report,inference_report=r.inference_report,ranking_report=r.ranking_report,discovery_report=r.discovery_report)
def test_to_dict():
    *_,r=run(); assert r.to_dict()['pipeline_sha256']==r.pipeline_sha256
def test_bad_stage_result():
    s,m,b=build_stack(); bad=CallableHypothesisEvidenceStage(lambda **kw:'bad')
    with pytest.raises(ValidationError): AutomatedComparativeAnalysisPipeline().run(study=s,matrix=m,observation_batch=b,policy=ComparativeAnalysisPolicy(bootstrap_resamples=100),hypothesis_evidence_stage=bad)
def test_bad_policy():
    s,m,b=build_stack();
    with pytest.raises(ValidationError): AutomatedComparativeAnalysisPipeline().run(study=s,matrix=m,observation_batch=b,policy='bad',hypothesis_evidence_stage=stage())
def test_stage_receives_discovery():
    s,m,b=build_stack(); seen={}
    def fn(**kw): seen.update(kw); return HypothesisEvidenceStageResult(sha256_json({'d':kw['discovery_report'].report_sha256}))
    AutomatedComparativeAnalysisPipeline().run(study=s,matrix=m,observation_batch=b,policy=ComparativeAnalysisPolicy(bootstrap_resamples=100),hypothesis_evidence_stage=CallableHypothesisEvidenceStage(fn)); assert 'discovery_report' in seen
def test_identity_has_all_boundaries():
    *_,r=run(); p=r.identity_payload(); assert all(k in p for k in ('statistics_report_sha256','inference_report_sha256','ranking_report_sha256','discovery_report_sha256','hypothesis_evidence_sha256'))

def test_canonical_observation_batch_sha_order_invariant():
    from scientific_campaign import (
        canonical_observation_batch_sha256,
    )

    s, m, batch = build_stack()

    reversed_batch = replace(
        batch,
        observations=tuple(
            reversed(batch.observations)
        ),
        provenance=tuple(
            reversed(batch.provenance)
        ),
    )

    assert (
        canonical_observation_batch_sha256(batch)
        ==
        canonical_observation_batch_sha256(
            reversed_batch
        )
    )


def test_canonical_k6_sha_matches_normal_k5_batch_sha():
    from scientific_campaign import (
        canonical_observation_batch_sha256,
    )

    s, m, batch = build_stack()

    # A normally constructed K5 batch is already canonical.
    # K6 therefore preserves its existing identity.
    assert (
        canonical_observation_batch_sha256(batch)
        == batch.batch_sha256
    )

def test_frozen_j7_adapter_returns_real_j7_report():
    from comparative_science import (
        ScientificEvidenceReport,
    )
    from scientific_campaign import (
        FrozenJ7HypothesisEvidenceStage,
    )

    s, m, batch = build_stack()

    result = AutomatedComparativeAnalysisPipeline().run(
        study=s,
        matrix=m,
        observation_batch=batch,
        policy=ComparativeAnalysisPolicy(
            bootstrap_resamples=200,
        ),
        hypothesis_evidence_stage=(
            FrozenJ7HypothesisEvidenceStage()
        ),
    )

    assert result.hypothesis_evidence is not None
    assert isinstance(
        result.hypothesis_evidence.payload,
        ScientificEvidenceReport,
    )
    assert (
        result.hypothesis_evidence.report_sha256
        ==
        result.hypothesis_evidence.payload.report_sha256
    )


def test_frozen_j7_adapter_pipeline_deterministic():
    from scientific_campaign import (
        FrozenJ7HypothesisEvidenceStage,
    )

    s, m, batch = build_stack()

    pipeline = AutomatedComparativeAnalysisPipeline()
    policy = ComparativeAnalysisPolicy(
        bootstrap_resamples=200,
    )

    a = pipeline.run(
        study=s,
        matrix=m,
        observation_batch=batch,
        policy=policy,
        hypothesis_evidence_stage=(
            FrozenJ7HypothesisEvidenceStage()
        ),
    )

    b = pipeline.run(
        study=s,
        matrix=m,
        observation_batch=batch,
        policy=policy,
        hypothesis_evidence_stage=(
            FrozenJ7HypothesisEvidenceStage()
        ),
    )

    assert a.pipeline_sha256 == b.pipeline_sha256
    assert (
        a.hypothesis_evidence.report_sha256
        ==
        b.hypothesis_evidence.report_sha256
    )


def test_frozen_j7_adapter_observation_order_invariant():
    from dataclasses import replace

    from scientific_campaign import (
        FrozenJ7HypothesisEvidenceStage,
    )

    s, m, batch = build_stack()

    reversed_batch = replace(
        batch,
        observations=tuple(
            reversed(batch.observations)
        ),
        provenance=tuple(
            reversed(batch.provenance)
        ),
    )

    pipeline = AutomatedComparativeAnalysisPipeline()
    policy = ComparativeAnalysisPolicy(
        bootstrap_resamples=200,
    )

    a = pipeline.run(
        study=s,
        matrix=m,
        observation_batch=batch,
        policy=policy,
        hypothesis_evidence_stage=(
            FrozenJ7HypothesisEvidenceStage()
        ),
    )

    b = pipeline.run(
        study=s,
        matrix=m,
        observation_batch=reversed_batch,
        policy=policy,
        hypothesis_evidence_stage=(
            FrozenJ7HypothesisEvidenceStage()
        ),
    )

    assert (
        a.hypothesis_evidence.report_sha256
        ==
        b.hypothesis_evidence.report_sha256
    )

    assert (
        a.pipeline_sha256
        ==
        b.pipeline_sha256
    )
