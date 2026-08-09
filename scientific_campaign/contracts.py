from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Mapping
from kernel.exceptions import ValidationError

def _text(name: str, value: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"{name} must be a non-empty string.")
    return value.strip()

def _positive_int(name: str, value: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValidationError(f"{name} must be a positive integer.")
    return value

def _nonnegative_int(name: str, value: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValidationError(f"{name} must be a non-negative integer.")
    return value

def _finite_nonnegative(name: str, value: float | int) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValidationError(f"{name} must be numeric.")
    value = float(value)
    if value != value or value in (float("inf"), float("-inf")):
        raise ValidationError(f"{name} must be finite.")
    if value < 0:
        raise ValidationError(f"{name} cannot be negative.")
    return value

def _canonical_metadata(value: Mapping[str, Any]) -> dict[str, Any]:
    if not isinstance(value, Mapping):
        raise ValidationError("metadata must be a mapping.")
    return {str(k): value[k] for k in sorted(value, key=lambda x: str(x))}

class CampaignMode(str, Enum):
    MANUAL = "manual"
    SCHEDULED = "scheduled"
    BATCH = "batch"

class FailurePolicy(str, Enum):
    FAIL_FAST = "fail_fast"
    CONTINUE = "continue"
    RETRY = "retry"

class AnalysisTrigger(str, Enum):
    AFTER_EACH_RUN = "after_each_run"
    AFTER_BATCH = "after_batch"
    CAMPAIGN_COMPLETE = "campaign_complete"

@dataclass(frozen=True, slots=True)
class StudyBinding:
    study_id: str
    study_sha256: str
    def __post_init__(self):
        object.__setattr__(self, "study_id", _text("study_id", self.study_id))
        digest = _text("study_sha256", self.study_sha256).lower()
        if len(digest) != 64 or any(ch not in "0123456789abcdef" for ch in digest):
            raise ValidationError("study_sha256 must be a 64-character hexadecimal digest.")
        object.__setattr__(self, "study_sha256", digest)
    def to_dict(self): return {"study_id": self.study_id, "study_sha256": self.study_sha256}

@dataclass(frozen=True, slots=True)
class CampaignInputBinding:
    input_id: str
    input_version: str
    input_kind: str
    content_sha256: str | None = None
    def __post_init__(self):
        object.__setattr__(self, "input_id", _text("input_id", self.input_id))
        object.__setattr__(self, "input_version", _text("input_version", self.input_version))
        object.__setattr__(self, "input_kind", _text("input_kind", self.input_kind))
        if self.content_sha256 is not None:
            digest = _text("content_sha256", self.content_sha256).lower()
            if len(digest) != 64 or any(ch not in "0123456789abcdef" for ch in digest):
                raise ValidationError("content_sha256 must be a 64-character hexadecimal digest.")
            object.__setattr__(self, "content_sha256", digest)
    def to_dict(self):
        return {"input_id": self.input_id, "input_version": self.input_version, "input_kind": self.input_kind, "content_sha256": self.content_sha256}

@dataclass(frozen=True, slots=True)
class CampaignTargetBinding:
    target_id: str
    provider_id: str
    model_id: str
    configuration_sha256: str | None = None
    def __post_init__(self):
        object.__setattr__(self, "target_id", _text("target_id", self.target_id))
        object.__setattr__(self, "provider_id", _text("provider_id", self.provider_id))
        object.__setattr__(self, "model_id", _text("model_id", self.model_id))
        if self.configuration_sha256 is not None:
            digest = _text("configuration_sha256", self.configuration_sha256).lower()
            if len(digest) != 64 or any(ch not in "0123456789abcdef" for ch in digest):
                raise ValidationError("configuration_sha256 must be a 64-character hexadecimal digest.")
            object.__setattr__(self, "configuration_sha256", digest)
    def to_dict(self):
        return {"target_id": self.target_id, "provider_id": self.provider_id, "model_id": self.model_id, "configuration_sha256": self.configuration_sha256}

@dataclass(frozen=True, slots=True)
class ExecutionBudget:
    max_runs: int
    max_failures: int = 0
    max_retries_per_run: int = 0
    max_wall_time_seconds: float = 0.0
    def __post_init__(self):
        object.__setattr__(self, "max_runs", _positive_int("max_runs", self.max_runs))
        object.__setattr__(self, "max_failures", _nonnegative_int("max_failures", self.max_failures))
        object.__setattr__(self, "max_retries_per_run", _nonnegative_int("max_retries_per_run", self.max_retries_per_run))
        object.__setattr__(self, "max_wall_time_seconds", _finite_nonnegative("max_wall_time_seconds", self.max_wall_time_seconds))
    def to_dict(self):
        return {"max_runs": self.max_runs, "max_failures": self.max_failures, "max_retries_per_run": self.max_retries_per_run, "max_wall_time_seconds": self.max_wall_time_seconds}

@dataclass(frozen=True, slots=True)
class CampaignExecutionPolicy:
    mode: CampaignMode = CampaignMode.BATCH
    failure_policy: FailurePolicy = FailurePolicy.FAIL_FAST
    concurrency: int = 1
    deterministic_order: bool = True
    def __post_init__(self):
        if not isinstance(self.mode, CampaignMode):
            try: object.__setattr__(self, "mode", CampaignMode(self.mode))
            except Exception as exc: raise ValidationError("invalid campaign mode.") from exc
        if not isinstance(self.failure_policy, FailurePolicy):
            try: object.__setattr__(self, "failure_policy", FailurePolicy(self.failure_policy))
            except Exception as exc: raise ValidationError("invalid failure policy.") from exc
        object.__setattr__(self, "concurrency", _positive_int("concurrency", self.concurrency))
        object.__setattr__(self, "deterministic_order", bool(self.deterministic_order))
    def to_dict(self):
        return {"mode": self.mode.value, "failure_policy": self.failure_policy.value, "concurrency": self.concurrency, "deterministic_order": self.deterministic_order}

@dataclass(frozen=True, slots=True)
class CampaignAnalysisPolicy:
    trigger: AnalysisTrigger = AnalysisTrigger.CAMPAIGN_COMPLETE
    require_complete_matrix: bool = True
    publish_observatory_snapshot: bool = True
    def __post_init__(self):
        if not isinstance(self.trigger, AnalysisTrigger):
            try: object.__setattr__(self, "trigger", AnalysisTrigger(self.trigger))
            except Exception as exc: raise ValidationError("invalid analysis trigger.") from exc
        object.__setattr__(self, "require_complete_matrix", bool(self.require_complete_matrix))
        object.__setattr__(self, "publish_observatory_snapshot", bool(self.publish_observatory_snapshot))
    def to_dict(self):
        return {"trigger": self.trigger.value, "require_complete_matrix": self.require_complete_matrix, "publish_observatory_snapshot": self.publish_observatory_snapshot}

@dataclass(frozen=True, slots=True)
class ScientificCampaignDefinition:
    campaign_id: str
    title: str
    study: StudyBinding
    inputs: tuple[CampaignInputBinding, ...]
    targets: tuple[CampaignTargetBinding, ...]
    budget: ExecutionBudget
    execution_policy: CampaignExecutionPolicy = CampaignExecutionPolicy()
    analysis_policy: CampaignAnalysisPolicy = CampaignAnalysisPolicy()
    metadata: Mapping[str, Any] = field(default_factory=dict)
    def __post_init__(self):
        object.__setattr__(self, "campaign_id", _text("campaign_id", self.campaign_id))
        object.__setattr__(self, "title", _text("title", self.title))
        if not isinstance(self.study, StudyBinding): raise ValidationError("study must be StudyBinding.")
        inputs = tuple(self.inputs)
        targets = tuple(self.targets)
        if not inputs: raise ValidationError("campaign inputs cannot be empty.")
        if not targets: raise ValidationError("campaign targets cannot be empty.")
        if any(not isinstance(x, CampaignInputBinding) for x in inputs): raise ValidationError("inputs must contain CampaignInputBinding values.")
        if any(not isinstance(x, CampaignTargetBinding) for x in targets): raise ValidationError("targets must contain CampaignTargetBinding values.")
        if len({x.input_id for x in inputs}) != len(inputs): raise ValidationError("campaign input IDs must be unique.")
        if len({x.target_id for x in targets}) != len(targets): raise ValidationError("campaign target IDs must be unique.")
        object.__setattr__(self, "inputs", tuple(sorted(inputs, key=lambda x: x.input_id)))
        object.__setattr__(self, "targets", tuple(sorted(targets, key=lambda x: x.target_id)))
        object.__setattr__(self, "metadata", _canonical_metadata(self.metadata))
    def identity_payload(self):
        return {
            "schema_version": "k1.0",
            "campaign_id": self.campaign_id,
            "title": self.title,
            "study": self.study.to_dict(),
            "inputs": [x.to_dict() for x in self.inputs],
            "targets": [x.to_dict() for x in self.targets],
            "budget": self.budget.to_dict(),
            "execution_policy": self.execution_policy.to_dict(),
            "analysis_policy": self.analysis_policy.to_dict(),
            "metadata": dict(self.metadata),
        }
