from dataclasses import replace
import pytest
from kernel.exceptions import ValidationError
from scientific_campaign import *

def study():
    return StudyBinding("STUDY-K1", "a" * 64)

def inputs():
    return (
        CampaignInputBinding("dataset:prime-gaps", "1", "dataset", "b" * 64),
        CampaignInputBinding("prompt:next-gap", "2", "prompt", "c" * 64),
    )

def targets():
    return (
        CampaignTargetBinding("model:gpt", "openai", "gpt-test", "d" * 64),
        CampaignTargetBinding("model:gemini", "google", "gemini-test", "e" * 64),
    )

def campaign():
    return ScientificCampaignDefinition(
        campaign_id="CAMPAIGN-K1",
        title="Automated comparative campaign",
        study=study(),
        inputs=inputs(),
        targets=targets(),
        budget=ExecutionBudget(max_runs=10, max_failures=2, max_retries_per_run=1, max_wall_time_seconds=3600),
        execution_policy=CampaignExecutionPolicy(mode=CampaignMode.BATCH, failure_policy=FailurePolicy.RETRY, concurrency=2, deterministic_order=True),
        analysis_policy=CampaignAnalysisPolicy(trigger=AnalysisTrigger.CAMPAIGN_COMPLETE, require_complete_matrix=True, publish_observatory_snapshot=True),
        metadata={"program": "PrimeAIExplorer", "phase": "K1"},
    )

def test_study_binding(): assert study().study_id == "STUDY-K1"
def test_study_bad_sha():
    with pytest.raises(ValidationError): StudyBinding("S", "bad")
def test_input_binding(): assert inputs()[0].input_kind == "dataset"
def test_input_bad_sha():
    with pytest.raises(ValidationError): CampaignInputBinding("a", "1", "dataset", "bad")
def test_target_binding(): assert targets()[0].provider_id == "openai"
def test_target_bad_sha():
    with pytest.raises(ValidationError): CampaignTargetBinding("a", "p", "m", "bad")
def test_budget(): assert ExecutionBudget(max_runs=4).max_runs == 4
def test_budget_zero_runs_rejected():
    with pytest.raises(ValidationError): ExecutionBudget(max_runs=0)
def test_budget_negative_failures_rejected():
    with pytest.raises(ValidationError): ExecutionBudget(max_runs=1, max_failures=-1)
def test_budget_negative_retries_rejected():
    with pytest.raises(ValidationError): ExecutionBudget(max_runs=1, max_retries_per_run=-1)
def test_budget_negative_walltime_rejected():
    with pytest.raises(ValidationError): ExecutionBudget(max_runs=1, max_wall_time_seconds=-1)
def test_execution_policy_defaults():
    v = CampaignExecutionPolicy()
    assert v.mode == CampaignMode.BATCH and v.failure_policy == FailurePolicy.FAIL_FAST
def test_execution_policy_string_enums():
    v = CampaignExecutionPolicy(mode="scheduled", failure_policy="continue")
    assert v.mode == CampaignMode.SCHEDULED and v.failure_policy == FailurePolicy.CONTINUE
def test_execution_policy_bad_mode():
    with pytest.raises(ValidationError): CampaignExecutionPolicy(mode="bad")
def test_execution_policy_bad_failure():
    with pytest.raises(ValidationError): CampaignExecutionPolicy(failure_policy="bad")
def test_execution_policy_bad_concurrency():
    with pytest.raises(ValidationError): CampaignExecutionPolicy(concurrency=0)
def test_analysis_policy_defaults(): assert CampaignAnalysisPolicy().trigger == AnalysisTrigger.CAMPAIGN_COMPLETE
def test_analysis_policy_string_enum(): assert CampaignAnalysisPolicy(trigger="after_batch").trigger == AnalysisTrigger.AFTER_BATCH
def test_analysis_policy_bad_trigger():
    with pytest.raises(ValidationError): CampaignAnalysisPolicy(trigger="bad")
def test_campaign_contract(): assert campaign().campaign_id == "CAMPAIGN-K1"
def test_campaign_empty_inputs_rejected():
    with pytest.raises(ValidationError): replace(campaign(), inputs=())
def test_campaign_empty_targets_rejected():
    with pytest.raises(ValidationError): replace(campaign(), targets=())
def test_campaign_duplicate_input_rejected():
    item = inputs()[0]
    with pytest.raises(ValidationError): replace(campaign(), inputs=(item, item))
def test_campaign_duplicate_target_rejected():
    item = targets()[0]
    with pytest.raises(ValidationError): replace(campaign(), targets=(item, item))
def test_campaign_input_order_canonical():
    a = campaign(); b = replace(a, inputs=tuple(reversed(a.inputs)))
    assert a.identity_payload() == b.identity_payload()
def test_campaign_target_order_canonical():
    a = campaign(); b = replace(a, targets=tuple(reversed(a.targets)))
    assert a.identity_payload() == b.identity_payload()
def test_campaign_metadata_order_canonical():
    a = campaign(); b = replace(a, metadata={"phase": "K1", "program": "PrimeAIExplorer"})
    assert a.identity_payload() == b.identity_payload()
def test_campaign_sha_stable(): assert campaign_sha256(campaign()) == campaign_sha256(campaign())
def test_campaign_sha_changes_with_policy():
    a = campaign(); b = replace(a, execution_policy=CampaignExecutionPolicy(concurrency=3))
    assert campaign_sha256(a) != campaign_sha256(b)
def test_campaign_namespace(): assert campaign_run_namespace(campaign()).startswith("K1-")
def test_plan_builds(): assert len(ScientificCampaignPlanner().build_plan(campaign()).cells) == 4
def test_plan_ordinals(): assert [x.ordinal for x in ScientificCampaignPlanner().build_plan(campaign()).cells] == [1,2,3,4]
def test_plan_run_ids_unique():
    ids = [x.run_id for x in ScientificCampaignPlanner().build_plan(campaign()).cells]
    assert len(ids) == len(set(ids))
def test_plan_sha_stable():
    p = ScientificCampaignPlanner()
    assert p.build_plan(campaign()).plan_sha256 == p.build_plan(campaign()).plan_sha256
def test_plan_stable_under_input_permutation():
    a = campaign(); b = replace(a, inputs=tuple(reversed(a.inputs))); p = ScientificCampaignPlanner()
    assert p.build_plan(a).plan_sha256 == p.build_plan(b).plan_sha256
def test_plan_stable_under_target_permutation():
    a = campaign(); b = replace(a, targets=tuple(reversed(a.targets))); p = ScientificCampaignPlanner()
    assert p.build_plan(a).plan_sha256 == p.build_plan(b).plan_sha256
def test_plan_budget_exceeded_rejected():
    v = replace(campaign(), budget=ExecutionBudget(max_runs=3))
    with pytest.raises(ValidationError): ScientificCampaignPlanner().build_plan(v)
def test_plan_records_campaign_sha():
    c = campaign(); plan = ScientificCampaignPlanner().build_plan(c)
    assert plan.campaign_sha256 == campaign_sha256(c)
def test_bridge_contract_count(): assert len(PHASE_K1_BRIDGES) == 3
def test_bridge_sources(): assert {x.source_phase for x in PHASE_K1_BRIDGES} == {"H","I","J"}
def test_bridge_validation(): assert validate_phase_k1_bridge(campaign()) == PHASE_K1_BRIDGES
def test_plan_to_dict_sha(): assert len(ScientificCampaignPlanner().build_plan(campaign()).to_dict()["plan_sha256"]) == 64
