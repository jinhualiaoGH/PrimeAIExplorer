from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Mapping

from kernel.exceptions import ValidationError
from scientific_campaign.identity import sha256_json


def _text(name: str, value: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"{name} must be a non-empty string.")
    return value.strip()


def _nonnegative_int(name: str, value: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValidationError(f"{name} must be a non-negative integer.")
    return value


def _positive_int(name: str, value: int) -> int:
    value = _nonnegative_int(name, value)
    if value == 0:
        raise ValidationError(f"{name} must be positive.")
    return value


def _bounded_float(
    name: str,
    value: float,
    *,
    minimum: float = 0.0,
    maximum: float = 1.0,
) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValidationError(f"{name} must be numeric.")
    value = float(value)
    if value < minimum or value > maximum:
        raise ValidationError(
            f"{name} must be between {minimum} and {maximum}."
        )
    return value


def _metadata(value: Mapping[str, Any] | None) -> dict[str, Any]:
    if value is None:
        return {}
    if not isinstance(value, Mapping):
        raise ValidationError("metadata must be a mapping.")
    return {
        str(key): value[key]
        for key in sorted(value, key=lambda item: str(item))
    }


class ResearchPriority(str, Enum):
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    CRITICAL = "critical"


class CriterionDirection(str, Enum):
    AT_LEAST = "at_least"
    AT_MOST = "at_most"
    EQUALS = "equals"


@dataclass(frozen=True, slots=True)
class ResearchQuestion:
    question_id: str
    text: str
    rationale: str = ""

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "question_id",
            _text("question_id", self.question_id),
        )
        object.__setattr__(
            self,
            "text",
            _text("text", self.text),
        )
        if self.rationale:
            object.__setattr__(
                self,
                "rationale",
                self.rationale.strip(),
            )

    def to_dict(self) -> dict[str, Any]:
        return {
            "question_id": self.question_id,
            "text": self.text,
            "rationale": self.rationale,
        }


@dataclass(frozen=True, slots=True)
class SuccessCriterion:
    criterion_id: str
    metric_id: str
    direction: CriterionDirection
    threshold: float
    required: bool = True
    description: str = ""

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "criterion_id",
            _text("criterion_id", self.criterion_id),
        )
        object.__setattr__(
            self,
            "metric_id",
            _text("metric_id", self.metric_id),
        )
        if not isinstance(self.direction, CriterionDirection):
            raise ValidationError(
                "direction must be CriterionDirection."
            )
        if isinstance(self.threshold, bool) or not isinstance(
            self.threshold,
            (int, float),
        ):
            raise ValidationError("threshold must be numeric.")
        object.__setattr__(
            self,
            "threshold",
            float(self.threshold),
        )
        object.__setattr__(
            self,
            "required",
            bool(self.required),
        )
        if self.description:
            object.__setattr__(
                self,
                "description",
                self.description.strip(),
            )

    def to_dict(self) -> dict[str, Any]:
        return {
            "criterion_id": self.criterion_id,
            "metric_id": self.metric_id,
            "direction": self.direction.value,
            "threshold": self.threshold,
            "required": self.required,
            "description": self.description,
        }


@dataclass(frozen=True, slots=True)
class ResourceEnvelope:
    max_campaigns: int
    max_total_runs: int
    max_parallel_campaigns: int = 1
    max_cost_units: float | None = None
    max_wall_clock_minutes: int | None = None

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "max_campaigns",
            _positive_int("max_campaigns", self.max_campaigns),
        )
        object.__setattr__(
            self,
            "max_total_runs",
            _positive_int("max_total_runs", self.max_total_runs),
        )
        object.__setattr__(
            self,
            "max_parallel_campaigns",
            _positive_int(
                "max_parallel_campaigns",
                self.max_parallel_campaigns,
            ),
        )
        if self.max_parallel_campaigns > self.max_campaigns:
            raise ValidationError(
                "max_parallel_campaigns cannot exceed max_campaigns."
            )
        if self.max_cost_units is not None:
            if isinstance(self.max_cost_units, bool) or not isinstance(
                self.max_cost_units,
                (int, float),
            ):
                raise ValidationError(
                    "max_cost_units must be numeric or None."
                )
            if float(self.max_cost_units) < 0.0:
                raise ValidationError(
                    "max_cost_units must be non-negative."
                )
            object.__setattr__(
                self,
                "max_cost_units",
                float(self.max_cost_units),
            )
        if self.max_wall_clock_minutes is not None:
            object.__setattr__(
                self,
                "max_wall_clock_minutes",
                _positive_int(
                    "max_wall_clock_minutes",
                    self.max_wall_clock_minutes,
                ),
            )

    def to_dict(self) -> dict[str, Any]:
        return {
            "max_campaigns": self.max_campaigns,
            "max_total_runs": self.max_total_runs,
            "max_parallel_campaigns": self.max_parallel_campaigns,
            "max_cost_units": self.max_cost_units,
            "max_wall_clock_minutes": self.max_wall_clock_minutes,
        }


@dataclass(frozen=True, slots=True)
class CampaignTemplateRef:
    template_id: str
    template_version: str
    purpose: str

    def __post_init__(self) -> None:
        for name in (
            "template_id",
            "template_version",
            "purpose",
        ):
            object.__setattr__(
                self,
                name,
                _text(name, getattr(self, name)),
            )

    def to_dict(self) -> dict[str, Any]:
        return {
            "template_id": self.template_id,
            "template_version": self.template_version,
            "purpose": self.purpose,
        }


@dataclass(frozen=True, slots=True)
class ResearchObjective:
    objective_id: str
    title: str
    questions: tuple[ResearchQuestion, ...]
    success_criteria: tuple[SuccessCriterion, ...]
    priority: ResearchPriority = ResearchPriority.NORMAL
    confidence_target: float = 0.95
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "objective_id",
            _text("objective_id", self.objective_id),
        )
        object.__setattr__(
            self,
            "title",
            _text("title", self.title),
        )

        questions = tuple(
            sorted(
                self.questions,
                key=lambda item: item.question_id,
            )
        )
        criteria = tuple(
            sorted(
                self.success_criteria,
                key=lambda item: item.criterion_id,
            )
        )

        if not questions:
            raise ValidationError(
                "research objective requires at least one question."
            )
        if not criteria:
            raise ValidationError(
                "research objective requires at least one success criterion."
            )
        if any(
            not isinstance(item, ResearchQuestion)
            for item in questions
        ):
            raise ValidationError(
                "questions must contain ResearchQuestion values."
            )
        if any(
            not isinstance(item, SuccessCriterion)
            for item in criteria
        ):
            raise ValidationError(
                "success_criteria must contain SuccessCriterion values."
            )

        question_ids = [
            item.question_id
            for item in questions
        ]
        criterion_ids = [
            item.criterion_id
            for item in criteria
        ]

        if len(question_ids) != len(set(question_ids)):
            raise ValidationError(
                "research question IDs must be unique."
            )
        if len(criterion_ids) != len(set(criterion_ids)):
            raise ValidationError(
                "success criterion IDs must be unique."
            )
        if not isinstance(self.priority, ResearchPriority):
            raise ValidationError(
                "priority must be ResearchPriority."
            )

        object.__setattr__(self, "questions", questions)
        object.__setattr__(self, "success_criteria", criteria)
        object.__setattr__(
            self,
            "confidence_target",
            _bounded_float(
                "confidence_target",
                self.confidence_target,
            ),
        )
        object.__setattr__(
            self,
            "metadata",
            _metadata(self.metadata),
        )

    def identity_payload(self) -> dict[str, Any]:
        return {
            "schema_version": "l1.0",
            "objective_id": self.objective_id,
            "title": self.title,
            "questions": [
                item.to_dict()
                for item in self.questions
            ],
            "success_criteria": [
                item.to_dict()
                for item in self.success_criteria
            ],
            "priority": self.priority.value,
            "confidence_target": self.confidence_target,
            "metadata": dict(self.metadata),
        }

    @property
    def objective_sha256(self) -> str:
        return sha256_json(self.identity_payload())

    def to_dict(self) -> dict[str, Any]:
        payload = self.identity_payload()
        payload["objective_sha256"] = self.objective_sha256
        return payload


@dataclass(frozen=True, slots=True)
class ResearchProgramDefinition:
    program_id: str
    title: str
    objectives: tuple[ResearchObjective, ...]
    campaign_templates: tuple[CampaignTemplateRef, ...]
    resource_envelope: ResourceEnvelope
    description: str = ""
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "program_id",
            _text("program_id", self.program_id),
        )
        object.__setattr__(
            self,
            "title",
            _text("title", self.title),
        )

        if self.description:
            object.__setattr__(
                self,
                "description",
                self.description.strip(),
            )

        objectives = tuple(
            sorted(
                self.objectives,
                key=lambda item: item.objective_id,
            )
        )
        templates = tuple(
            sorted(
                self.campaign_templates,
                key=lambda item: (
                    item.template_id,
                    item.template_version,
                ),
            )
        )

        if not objectives:
            raise ValidationError(
                "research program requires at least one objective."
            )
        if not templates:
            raise ValidationError(
                "research program requires at least one campaign template."
            )
        if any(
            not isinstance(item, ResearchObjective)
            for item in objectives
        ):
            raise ValidationError(
                "objectives must contain ResearchObjective values."
            )
        if any(
            not isinstance(item, CampaignTemplateRef)
            for item in templates
        ):
            raise ValidationError(
                "campaign_templates must contain CampaignTemplateRef values."
            )
        if not isinstance(self.resource_envelope, ResourceEnvelope):
            raise ValidationError(
                "resource_envelope must be ResourceEnvelope."
            )

        objective_ids = [
            item.objective_id
            for item in objectives
        ]
        template_keys = [
            (item.template_id, item.template_version)
            for item in templates
        ]

        if len(objective_ids) != len(set(objective_ids)):
            raise ValidationError(
                "research objective IDs must be unique."
            )
        if len(template_keys) != len(set(template_keys)):
            raise ValidationError(
                "campaign template references must be unique."
            )

        object.__setattr__(
            self,
            "objectives",
            objectives,
        )
        object.__setattr__(
            self,
            "campaign_templates",
            templates,
        )
        object.__setattr__(
            self,
            "metadata",
            _metadata(self.metadata),
        )

    def identity_payload(self) -> dict[str, Any]:
        return {
            "schema_version": "l1.0",
            "program_id": self.program_id,
            "title": self.title,
            "description": self.description,
            "objectives": [
                item.to_dict()
                for item in self.objectives
            ],
            "campaign_templates": [
                item.to_dict()
                for item in self.campaign_templates
            ],
            "resource_envelope": self.resource_envelope.to_dict(),
            "metadata": dict(self.metadata),
        }

    @property
    def program_sha256(self) -> str:
        return sha256_json(self.identity_payload())

    def to_dict(self) -> dict[str, Any]:
        payload = self.identity_payload()
        payload["program_sha256"] = self.program_sha256
        return payload
