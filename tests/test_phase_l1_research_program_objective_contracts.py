from dataclasses import replace

import pytest

from kernel.exceptions import ValidationError
from research_program import (
    CampaignTemplateRef,
    CriterionDirection,
    ResearchObjective,
    ResearchPriority,
    ResearchProgramDefinition,
    ResearchQuestion,
    ResourceEnvelope,
    SuccessCriterion,
)


def question(qid="Q1"):
    return ResearchQuestion(
        qid,
        "Does the candidate model improve predictive accuracy?",
        "Establish a measurable comparative research question.",
    )


def criterion(cid="C1"):
    return SuccessCriterion(
        cid,
        "accuracy",
        CriterionDirection.AT_LEAST,
        0.80,
    )


def objective(oid="OBJ-1"):
    return ResearchObjective(
        objective_id=oid,
        title="Measure predictive improvement",
        questions=(
            question("Q2"),
            question("Q1"),
        ),
        success_criteria=(
            criterion("C2"),
            criterion("C1"),
        ),
        priority=ResearchPriority.HIGH,
        confidence_target=0.95,
        metadata={
            "owner": "science",
            "domain": "model-comparison",
        },
    )


def template(tid="TPL-A", version="1"):
    return CampaignTemplateRef(
        tid,
        version,
        "comparative model campaign",
    )


def envelope():
    return ResourceEnvelope(
        max_campaigns=20,
        max_total_runs=10000,
        max_parallel_campaigns=4,
        max_cost_units=500.0,
        max_wall_clock_minutes=1440,
    )


def program():
    return ResearchProgramDefinition(
        program_id="PROGRAM-L1",
        title="PrimeAIExplorer autonomous research program",
        description="Controlled research-program definition.",
        objectives=(
            objective("OBJ-2"),
            objective("OBJ-1"),
        ),
        campaign_templates=(
            template("TPL-B"),
            template("TPL-A"),
        ),
        resource_envelope=envelope(),
        metadata={
            "mode": "controlled",
            "phase": "L",
        },
    )


def test_question():
    assert question().question_id == "Q1"


def test_question_text_required():
    with pytest.raises(ValidationError):
        ResearchQuestion("Q1", "")


def test_question_id_required():
    with pytest.raises(ValidationError):
        ResearchQuestion("", "x")


def test_criterion():
    assert criterion().direction is CriterionDirection.AT_LEAST


def test_criterion_numeric_threshold():
    with pytest.raises(ValidationError):
        SuccessCriterion(
            "C1",
            "accuracy",
            CriterionDirection.AT_LEAST,
            "bad",
        )


def test_criterion_direction_required():
    with pytest.raises(ValidationError):
        SuccessCriterion(
            "C1",
            "accuracy",
            "at_least",
            0.8,
        )


def test_envelope():
    assert envelope().max_campaigns == 20


def test_envelope_positive_campaigns():
    with pytest.raises(ValidationError):
        replace(envelope(), max_campaigns=0)


def test_envelope_positive_runs():
    with pytest.raises(ValidationError):
        replace(envelope(), max_total_runs=0)


def test_parallel_not_above_campaigns():
    with pytest.raises(ValidationError):
        ResourceEnvelope(
            max_campaigns=2,
            max_total_runs=10,
            max_parallel_campaigns=3,
        )


def test_negative_cost_rejected():
    with pytest.raises(ValidationError):
        replace(envelope(), max_cost_units=-1.0)


def test_template():
    assert template().template_version == "1"


def test_template_requires_purpose():
    with pytest.raises(ValidationError):
        CampaignTemplateRef("T", "1", "")


def test_objective():
    assert objective().priority is ResearchPriority.HIGH


def test_objective_sha():
    assert len(objective().objective_sha256) == 64


def test_objective_to_dict():
    obj = objective()
    assert obj.to_dict()["objective_sha256"] == obj.objective_sha256


def test_objective_requires_questions():
    with pytest.raises(ValidationError):
        replace(objective(), questions=())


def test_objective_requires_criteria():
    with pytest.raises(ValidationError):
        replace(objective(), success_criteria=())


def test_duplicate_questions_rejected():
    q = question()
    with pytest.raises(ValidationError):
        replace(objective(), questions=(q, q))


def test_duplicate_criteria_rejected():
    c = criterion()
    with pytest.raises(ValidationError):
        replace(objective(), success_criteria=(c, c))


def test_confidence_bounds_low():
    with pytest.raises(ValidationError):
        replace(objective(), confidence_target=-0.1)


def test_confidence_bounds_high():
    with pytest.raises(ValidationError):
        replace(objective(), confidence_target=1.1)


def test_objective_question_order_canonical():
    a = objective()
    b = replace(
        a,
        questions=tuple(reversed(a.questions)),
    )
    assert a.objective_sha256 == b.objective_sha256


def test_objective_criterion_order_canonical():
    a = objective()
    b = replace(
        a,
        success_criteria=tuple(
            reversed(a.success_criteria)
        ),
    )
    assert a.objective_sha256 == b.objective_sha256


def test_objective_metadata_order_canonical():
    a = objective()
    b = replace(
        a,
        metadata={
            "domain": "model-comparison",
            "owner": "science",
        },
    )
    assert a.objective_sha256 == b.objective_sha256


def test_program():
    assert program().program_id == "PROGRAM-L1"


def test_program_sha():
    assert len(program().program_sha256) == 64


def test_program_to_dict():
    p = program()
    assert p.to_dict()["program_sha256"] == p.program_sha256


def test_program_requires_objectives():
    with pytest.raises(ValidationError):
        replace(program(), objectives=())


def test_program_requires_templates():
    with pytest.raises(ValidationError):
        replace(program(), campaign_templates=())


def test_program_requires_envelope():
    with pytest.raises(ValidationError):
        replace(program(), resource_envelope="bad")


def test_duplicate_objectives_rejected():
    obj = objective()
    with pytest.raises(ValidationError):
        replace(program(), objectives=(obj, obj))


def test_duplicate_templates_rejected():
    ref = template()
    with pytest.raises(ValidationError):
        replace(program(), campaign_templates=(ref, ref))


def test_program_objective_order_canonical():
    a = program()
    b = replace(
        a,
        objectives=tuple(reversed(a.objectives)),
    )
    assert a.program_sha256 == b.program_sha256


def test_program_template_order_canonical():
    a = program()
    b = replace(
        a,
        campaign_templates=tuple(
            reversed(a.campaign_templates)
        ),
    )
    assert a.program_sha256 == b.program_sha256


def test_program_metadata_order_canonical():
    a = program()
    b = replace(
        a,
        metadata={
            "phase": "L",
            "mode": "controlled",
        },
    )
    assert a.program_sha256 == b.program_sha256


def test_program_deterministic():
    assert program().program_sha256 == program().program_sha256


def test_program_sha_changes_with_resource_budget():
    a = program()
    b = replace(
        a,
        resource_envelope=replace(
            a.resource_envelope,
            max_total_runs=9999,
        ),
    )
    assert a.program_sha256 != b.program_sha256


def test_program_sha_changes_with_objective():
    a = program()
    first = replace(
        a.objectives[0],
        title="Changed objective",
    )
    b = replace(
        a,
        objectives=(
            first,
            a.objectives[1],
        ),
    )
    assert a.program_sha256 != b.program_sha256


def test_program_sha_changes_with_template():
    a = program()
    first = replace(
        a.campaign_templates[0],
        purpose="changed",
    )
    b = replace(
        a,
        campaign_templates=(
            first,
            a.campaign_templates[1],
        ),
    )
    assert a.program_sha256 != b.program_sha256
