from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import math
from typing import Any

from kernel.exceptions import ValidationError
from scientific_campaign.identity import sha256_json


def _text(name: str, value: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"{name} must be a non-empty string.")
    return value.strip()


def _optional_text(name: str, value: str) -> str:
    if not isinstance(value, str):
        raise ValidationError(f"{name} must be a string.")
    return value.strip()


def _sha(name: str, value: str) -> str:
    value = _text(name, value).lower()
    if len(value) != 64 or any(
        char not in "0123456789abcdef"
        for char in value
    ):
        raise ValidationError(
            f"{name} must be a 64-character hexadecimal digest."
        )
    return value


def _sha_tuple(name: str, values) -> tuple[str, ...]:
    result = tuple(
        sorted(
            {
                _sha(name, item)
                for item in values
            }
        )
    )
    return result


def _finite(name: str, value: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValidationError(f"{name} must be numeric.")
    value = float(value)
    if not math.isfinite(value):
        raise ValidationError(f"{name} must be finite.")
    return value


def _unit(name: str, value: float) -> float:
    value = _finite(name, value)
    if value < 0.0 or value > 1.0:
        raise ValidationError(
            f"{name} must be between 0.0 and 1.0."
        )
    return value


class TheoryStatus(str, Enum):
    PROPOSED = "proposed"
    ACTIVE = "active"
    CHALLENGED = "challenged"
    REJECTED = "rejected"
    SUPERSEDED = "superseded"


class PredictionKind(str, Enum):
    RETRODICTIVE = "retrodictive"
    DERIVED = "derived"
    NOVEL = "novel"


class EvidenceRelation(str, Enum):
    SUPPORTS = "supports"
    REFUTES = "refutes"
    CONSTRAINS = "constrains"
    NEUTRAL = "neutral"


class MechanismRelation(str, Enum):
    CAUSES = "causes"
    MEDIATES = "mediates"
    CONSTRAINS = "constrains"
    TRANSFORMS = "transforms"
    CORRESPONDS = "corresponds"


@dataclass(frozen=True, slots=True)
class TheoryScope:
    domain: str
    coordinates: tuple[tuple[str, str], ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "domain",
            _text("domain", self.domain),
        )
        coordinates = tuple(
            sorted(
                (
                    _text("coordinate_name", name),
                    _text("coordinate_value", value),
                )
                for name, value in self.coordinates
            )
        )
        names = [name for name, _ in coordinates]
        if len(names) != len(set(names)):
            raise ValidationError(
                "theory scope coordinate names must be unique."
            )
        object.__setattr__(self, "coordinates", coordinates)

    def to_dict(self) -> dict[str, Any]:
        return {
            "domain": self.domain,
            "coordinates": [
                [name, value]
                for name, value in self.coordinates
            ],
        }


@dataclass(frozen=True, slots=True)
class TheoryAssumption:
    assumption_id: str
    statement: str
    testable: bool
    source_artifact_sha256s: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "assumption_id",
            _text("assumption_id", self.assumption_id),
        )
        object.__setattr__(
            self,
            "statement",
            _text("statement", self.statement),
        )
        object.__setattr__(self, "testable", bool(self.testable))
        object.__setattr__(
            self,
            "source_artifact_sha256s",
            _sha_tuple(
                "source_artifact_sha256",
                self.source_artifact_sha256s,
            ),
        )

    def identity_payload(self) -> dict[str, Any]:
        return {
            "schema_version": "n1.0",
            "statement": self.statement,
            "testable": self.testable,
            "source_artifact_sha256s":
                list(self.source_artifact_sha256s),
        }

    @property
    def assumption_sha256(self) -> str:
        return sha256_json(self.identity_payload())


@dataclass(frozen=True, slots=True)
class TheoryMechanism:
    mechanism_id: str
    statement: str
    relation: MechanismRelation
    input_concepts: tuple[str, ...]
    output_concepts: tuple[str, ...]

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "mechanism_id",
            _text("mechanism_id", self.mechanism_id),
        )
        object.__setattr__(
            self,
            "statement",
            _text("statement", self.statement),
        )
        if not isinstance(self.relation, MechanismRelation):
            raise ValidationError(
                "relation must be MechanismRelation."
            )
        inputs = tuple(
            sorted(
                {
                    _text("input_concept", item)
                    for item in self.input_concepts
                }
            )
        )
        outputs = tuple(
            sorted(
                {
                    _text("output_concept", item)
                    for item in self.output_concepts
                }
            )
        )
        if not inputs:
            raise ValidationError(
                "theory mechanism requires input concepts."
            )
        if not outputs:
            raise ValidationError(
                "theory mechanism requires output concepts."
            )
        object.__setattr__(self, "input_concepts", inputs)
        object.__setattr__(self, "output_concepts", outputs)

    def identity_payload(self) -> dict[str, Any]:
        return {
            "schema_version": "n1.0",
            "statement": self.statement,
            "relation": self.relation.value,
            "input_concepts": list(self.input_concepts),
            "output_concepts": list(self.output_concepts),
        }

    @property
    def mechanism_sha256(self) -> str:
        return sha256_json(self.identity_payload())


@dataclass(frozen=True, slots=True)
class TheoryPrediction:
    prediction_id: str
    statement: str
    metric_id: str
    kind: PredictionKind
    derivation_evidence_sha256s: tuple[str, ...]
    validation_evidence_sha256s: tuple[str, ...] = ()
    falsification_condition: str = ""

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "prediction_id",
            _text("prediction_id", self.prediction_id),
        )
        object.__setattr__(
            self,
            "statement",
            _text("statement", self.statement),
        )
        object.__setattr__(
            self,
            "metric_id",
            _text("metric_id", self.metric_id),
        )
        if not isinstance(self.kind, PredictionKind):
            raise ValidationError(
                "kind must be PredictionKind."
            )

        derivation = _sha_tuple(
            "derivation_evidence_sha256",
            self.derivation_evidence_sha256s,
        )
        validation = _sha_tuple(
            "validation_evidence_sha256",
            self.validation_evidence_sha256s,
        )

        if not derivation:
            raise ValidationError(
                "theory prediction requires derivation evidence."
            )
        if set(derivation) & set(validation):
            raise ValidationError(
                "prediction derivation evidence and validation evidence must be disjoint."
            )
        if (
            self.kind is PredictionKind.NOVEL
            and not _optional_text(
                "falsification_condition",
                self.falsification_condition,
            )
        ):
            raise ValidationError(
                "novel prediction requires a falsification condition."
            )

        object.__setattr__(
            self,
            "derivation_evidence_sha256s",
            derivation,
        )
        object.__setattr__(
            self,
            "validation_evidence_sha256s",
            validation,
        )
        object.__setattr__(
            self,
            "falsification_condition",
            _optional_text(
                "falsification_condition",
                self.falsification_condition,
            ),
        )

    @property
    def independently_validated(self) -> bool:
        return bool(self.validation_evidence_sha256s)

    def identity_payload(self) -> dict[str, Any]:
        return {
            "schema_version": "n1.0",
            "statement": self.statement,
            "metric_id": self.metric_id,
            "kind": self.kind.value,
            "derivation_evidence_sha256s":
                list(self.derivation_evidence_sha256s),
            "validation_evidence_sha256s":
                list(self.validation_evidence_sha256s),
            "falsification_condition":
                self.falsification_condition,
        }

    @property
    def prediction_sha256(self) -> str:
        return sha256_json(self.identity_payload())


@dataclass(frozen=True, slots=True)
class TheoryEvidenceLink:
    evidence_id: str
    evidence_sha256: str
    relation: EvidenceRelation
    strength: float
    reliability: float
    source_provenance_graph_sha256: str

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "evidence_id",
            _text("evidence_id", self.evidence_id),
        )
        object.__setattr__(
            self,
            "evidence_sha256",
            _sha("evidence_sha256", self.evidence_sha256),
        )
        if not isinstance(self.relation, EvidenceRelation):
            raise ValidationError(
                "relation must be EvidenceRelation."
            )
        object.__setattr__(
            self,
            "strength",
            _unit("strength", self.strength),
        )
        object.__setattr__(
            self,
            "reliability",
            _unit("reliability", self.reliability),
        )
        object.__setattr__(
            self,
            "source_provenance_graph_sha256",
            _sha(
                "source_provenance_graph_sha256",
                self.source_provenance_graph_sha256,
            ),
        )

    def identity_payload(self) -> dict[str, Any]:
        return {
            "schema_version": "n1.0",
            "evidence_sha256": self.evidence_sha256,
            "relation": self.relation.value,
            "strength": self.strength,
            "reliability": self.reliability,
            "source_provenance_graph_sha256":
                self.source_provenance_graph_sha256,
        }

    @property
    def link_sha256(self) -> str:
        return sha256_json(self.identity_payload())


@dataclass(frozen=True, slots=True)
class TheoryProvenance:
    discovery_artifact_sha256s: tuple[str, ...]
    hypothesis_sha256s: tuple[str, ...]
    provenance_graph_sha256s: tuple[str, ...]

    def __post_init__(self) -> None:
        discoveries = _sha_tuple(
            "discovery_artifact_sha256",
            self.discovery_artifact_sha256s,
        )
        hypotheses = _sha_tuple(
            "hypothesis_sha256",
            self.hypothesis_sha256s,
        )
        graphs = _sha_tuple(
            "provenance_graph_sha256",
            self.provenance_graph_sha256s,
        )
        if len(discoveries) < 2:
            raise ValidationError(
                "theory provenance requires at least two discovery artifacts."
            )
        if not hypotheses:
            raise ValidationError(
                "theory provenance requires source hypotheses."
            )
        if not graphs:
            raise ValidationError(
                "theory provenance requires provenance graphs."
            )
        object.__setattr__(
            self,
            "discovery_artifact_sha256s",
            discoveries,
        )
        object.__setattr__(
            self,
            "hypothesis_sha256s",
            hypotheses,
        )
        object.__setattr__(
            self,
            "provenance_graph_sha256s",
            graphs,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "discovery_artifact_sha256s":
                list(self.discovery_artifact_sha256s),
            "hypothesis_sha256s":
                list(self.hypothesis_sha256s),
            "provenance_graph_sha256s":
                list(self.provenance_graph_sha256s),
        }


@dataclass(frozen=True, slots=True)
class ScientificTheory:
    theory_id: str
    title: str
    statement: str
    scope: TheoryScope
    assumptions: tuple[TheoryAssumption, ...]
    mechanisms: tuple[TheoryMechanism, ...]
    predictions: tuple[TheoryPrediction, ...]
    evidence_links: tuple[TheoryEvidenceLink, ...]
    provenance: TheoryProvenance
    status: TheoryStatus = TheoryStatus.PROPOSED

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "theory_id",
            _text("theory_id", self.theory_id),
        )
        object.__setattr__(
            self,
            "title",
            _text("title", self.title),
        )
        object.__setattr__(
            self,
            "statement",
            _text("statement", self.statement),
        )

        if not isinstance(self.scope, TheoryScope):
            raise ValidationError(
                "scope must be TheoryScope."
            )
        if not isinstance(self.provenance, TheoryProvenance):
            raise ValidationError(
                "provenance must be TheoryProvenance."
            )
        if not isinstance(self.status, TheoryStatus):
            raise ValidationError(
                "status must be TheoryStatus."
            )

        assumptions = tuple(
            sorted(
                self.assumptions,
                key=lambda item: item.assumption_sha256,
            )
        )
        mechanisms = tuple(
            sorted(
                self.mechanisms,
                key=lambda item: item.mechanism_sha256,
            )
        )
        predictions = tuple(
            sorted(
                self.predictions,
                key=lambda item: item.prediction_sha256,
            )
        )
        evidence_links = tuple(
            sorted(
                self.evidence_links,
                key=lambda item: item.link_sha256,
            )
        )

        if not assumptions:
            raise ValidationError(
                "scientific theory requires explicit assumptions."
            )
        if not mechanisms:
            raise ValidationError(
                "scientific theory requires explanatory mechanisms."
            )
        if not predictions:
            raise ValidationError(
                "scientific theory requires predictions."
            )
        if not evidence_links:
            raise ValidationError(
                "scientific theory requires evidence links."
            )

        if any(
            not isinstance(item, TheoryAssumption)
            for item in assumptions
        ):
            raise ValidationError(
                "assumptions must contain TheoryAssumption values."
            )
        if any(
            not isinstance(item, TheoryMechanism)
            for item in mechanisms
        ):
            raise ValidationError(
                "mechanisms must contain TheoryMechanism values."
            )
        if any(
            not isinstance(item, TheoryPrediction)
            for item in predictions
        ):
            raise ValidationError(
                "predictions must contain TheoryPrediction values."
            )
        if any(
            not isinstance(item, TheoryEvidenceLink)
            for item in evidence_links
        ):
            raise ValidationError(
                "evidence_links must contain TheoryEvidenceLink values."
            )

        if not any(
            item.kind is PredictionKind.NOVEL
            for item in predictions
        ):
            raise ValidationError(
                "scientific theory requires at least one novel prediction."
            )

        for values, label in (
            (
                [item.assumption_sha256 for item in assumptions],
                "assumptions",
            ),
            (
                [item.mechanism_sha256 for item in mechanisms],
                "mechanisms",
            ),
            (
                [item.prediction_sha256 for item in predictions],
                "predictions",
            ),
            (
                [item.link_sha256 for item in evidence_links],
                "evidence links",
            ),
        ):
            if len(values) != len(set(values)):
                raise ValidationError(
                    f"scientific theory contains duplicate {label}."
                )

        object.__setattr__(self, "assumptions", assumptions)
        object.__setattr__(self, "mechanisms", mechanisms)
        object.__setattr__(self, "predictions", predictions)
        object.__setattr__(self, "evidence_links", evidence_links)

    @property
    def novel_predictions(self) -> tuple[TheoryPrediction, ...]:
        return tuple(
            item
            for item in self.predictions
            if item.kind is PredictionKind.NOVEL
        )

    def identity_payload(self) -> dict[str, Any]:
        return {
            "schema_version": "n1.0",
            "title": self.title,
            "statement": self.statement,
            "scope": self.scope.to_dict(),
            "assumption_sha256s": [
                item.assumption_sha256
                for item in self.assumptions
            ],
            "mechanism_sha256s": [
                item.mechanism_sha256
                for item in self.mechanisms
            ],
            "prediction_sha256s": [
                item.prediction_sha256
                for item in self.predictions
            ],
            "evidence_link_sha256s": [
                item.link_sha256
                for item in self.evidence_links
            ],
            "provenance": self.provenance.to_dict(),
            "status": self.status.value,
        }

    @property
    def theory_sha256(self) -> str:
        return sha256_json(self.identity_payload())

    def to_dict(self) -> dict[str, Any]:
        p = self.identity_payload()
        p["theory_id"] = self.theory_id
        p["theory_sha256"] = self.theory_sha256
        return p


@dataclass(frozen=True, slots=True)
class ExplanatoryModel:
    model_id: str
    theory_sha256: str
    explained_artifact_sha256s: tuple[str, ...]
    coverage: float
    parsimony: float

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "model_id",
            _text("model_id", self.model_id),
        )
        object.__setattr__(
            self,
            "theory_sha256",
            _sha("theory_sha256", self.theory_sha256),
        )
        explained = _sha_tuple(
            "explained_artifact_sha256",
            self.explained_artifact_sha256s,
        )
        if len(explained) < 2:
            raise ValidationError(
                "explanatory model must cover at least two artifacts."
            )
        object.__setattr__(
            self,
            "explained_artifact_sha256s",
            explained,
        )
        object.__setattr__(
            self,
            "coverage",
            _unit("coverage", self.coverage),
        )
        object.__setattr__(
            self,
            "parsimony",
            _unit("parsimony", self.parsimony),
        )

    def identity_payload(self) -> dict[str, Any]:
        return {
            "schema_version": "n1.0",
            "theory_sha256": self.theory_sha256,
            "explained_artifact_sha256s":
                list(self.explained_artifact_sha256s),
            "coverage": self.coverage,
            "parsimony": self.parsimony,
        }

    @property
    def model_sha256(self) -> str:
        return sha256_json(self.identity_payload())


@dataclass(frozen=True, slots=True)
class TheoryCandidateSet:
    candidate_set_id: str
    program_id: str
    program_sha256: str
    theories: tuple[ScientificTheory, ...]
    models: tuple[ExplanatoryModel, ...]

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "candidate_set_id",
            _text("candidate_set_id", self.candidate_set_id),
        )
        object.__setattr__(
            self,
            "program_id",
            _text("program_id", self.program_id),
        )
        object.__setattr__(
            self,
            "program_sha256",
            _sha("program_sha256", self.program_sha256),
        )

        theories = tuple(
            sorted(
                self.theories,
                key=lambda item: item.theory_sha256,
            )
        )
        models = tuple(
            sorted(
                self.models,
                key=lambda item: item.model_sha256,
            )
        )

        if not theories:
            raise ValidationError(
                "theory candidate set requires theories."
            )
        if not models:
            raise ValidationError(
                "theory candidate set requires explanatory models."
            )
        if any(
            not isinstance(item, ScientificTheory)
            for item in theories
        ):
            raise ValidationError(
                "theories must contain ScientificTheory values."
            )
        if any(
            not isinstance(item, ExplanatoryModel)
            for item in models
        ):
            raise ValidationError(
                "models must contain ExplanatoryModel values."
            )

        theory_hashes = {
            item.theory_sha256
            for item in theories
        }
        if any(
            item.theory_sha256 not in theory_hashes
            for item in models
        ):
            raise ValidationError(
                "explanatory model references unknown theory."
            )

        if len(theory_hashes) != len(theories):
            raise ValidationError(
                "theory candidate set contains duplicate theory identities."
            )

        model_hashes = [item.model_sha256 for item in models]
        if len(model_hashes) != len(set(model_hashes)):
            raise ValidationError(
                "theory candidate set contains duplicate explanatory models."
            )

        object.__setattr__(self, "theories", theories)
        object.__setattr__(self, "models", models)

    def identity_payload(self) -> dict[str, Any]:
        return {
            "schema_version": "n1.0",
            "program_id": self.program_id,
            "program_sha256": self.program_sha256,
            "theory_sha256s": [
                item.theory_sha256
                for item in self.theories
            ],
            "model_sha256s": [
                item.model_sha256
                for item in self.models
            ],
        }

    @property
    def candidate_set_sha256(self) -> str:
        return sha256_json(self.identity_payload())

    def to_dict(self) -> dict[str, Any]:
        p = self.identity_payload()
        p["candidate_set_id"] = self.candidate_set_id
        p["candidate_set_sha256"] = self.candidate_set_sha256
        return p
