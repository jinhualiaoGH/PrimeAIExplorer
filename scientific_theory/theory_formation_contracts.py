from __future__ import annotations
from dataclasses import dataclass
from enum import Enum
import math
from kernel.exceptions import ValidationError
from scientific_campaign.identity import sha256_json

def _text(name, value):
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"{name} must be a non-empty string.")
    return value.strip()

def _sha(name, value):
    value = _text(name, value).lower()
    if len(value) != 64 or any(c not in "0123456789abcdef" for c in value):
        raise ValidationError(f"{name} must be a 64-character hexadecimal digest.")
    return value

def _unit(name, value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValidationError(f"{name} must be numeric.")
    value = float(value)
    if not math.isfinite(value) or not 0.0 <= value <= 1.0:
        raise ValidationError(f"{name} must be between 0.0 and 1.0.")
    return value

class FormationStrategy(str, Enum):
    MECHANISM_FIRST = "mechanism_first"
    SCOPE_FIRST = "scope_first"
    EVIDENCE_FIRST = "evidence_first"
    HYBRID = "hybrid"

class ExplanatoryClaimKind(str, Enum):
    MECHANISTIC = "mechanistic"
    STRUCTURAL = "structural"
    STATISTICAL = "statistical"
    INFORMATIONAL = "informational"

@dataclass(frozen=True, slots=True)
class TheoryFormationPolicy:
    strategy: FormationStrategy = FormationStrategy.HYBRID
    minimum_cluster_coherence: float = 0.60
    minimum_discovery_support: int = 2
    require_mechanism_cluster: bool = True
    maximum_candidates: int = 8

    def __post_init__(self):
        if not isinstance(self.strategy, FormationStrategy):
            raise ValidationError("strategy must be FormationStrategy.")
        object.__setattr__(self, "minimum_cluster_coherence", _unit("minimum_cluster_coherence", self.minimum_cluster_coherence))
        if isinstance(self.minimum_discovery_support, bool) or not isinstance(self.minimum_discovery_support, int) or self.minimum_discovery_support < 2:
            raise ValidationError("minimum_discovery_support must be an integer >= 2.")
        if isinstance(self.maximum_candidates, bool) or not isinstance(self.maximum_candidates, int) or self.maximum_candidates < 1:
            raise ValidationError("maximum_candidates must be an integer >= 1.")
        object.__setattr__(self, "require_mechanism_cluster", bool(self.require_mechanism_cluster))

    def to_dict(self):
        return {
            "strategy": self.strategy.value,
            "minimum_cluster_coherence": self.minimum_cluster_coherence,
            "minimum_discovery_support": self.minimum_discovery_support,
            "require_mechanism_cluster": self.require_mechanism_cluster,
            "maximum_candidates": self.maximum_candidates,
        }

    @property
    def policy_sha256(self):
        return sha256_json({"schema_version": "n3.0", **self.to_dict()})

@dataclass(frozen=True, slots=True)
class ExplanatoryClaim:
    claim_id: str
    kind: ExplanatoryClaimKind
    statement: str
    supporting_discovery_sha256s: tuple[str, ...]
    source_cluster_sha256s: tuple[str, ...]

    def __post_init__(self):
        object.__setattr__(self, "claim_id", _text("claim_id", self.claim_id))
        if not isinstance(self.kind, ExplanatoryClaimKind):
            raise ValidationError("kind must be ExplanatoryClaimKind.")
        object.__setattr__(self, "statement", _text("statement", self.statement))
        discoveries = tuple(sorted({_sha("supporting_discovery_sha256", x) for x in self.supporting_discovery_sha256s}))
        clusters = tuple(sorted({_sha("source_cluster_sha256", x) for x in self.source_cluster_sha256s}))
        if len(discoveries) < 2:
            raise ValidationError("explanatory claim requires at least two supporting discoveries.")
        if not clusters:
            raise ValidationError("explanatory claim requires source clusters.")
        object.__setattr__(self, "supporting_discovery_sha256s", discoveries)
        object.__setattr__(self, "source_cluster_sha256s", clusters)

    @property
    def claim_sha256(self):
        return sha256_json({
            "schema_version": "n3.0",
            "kind": self.kind.value,
            "statement": self.statement,
            "supporting_discovery_sha256s": list(self.supporting_discovery_sha256s),
            "source_cluster_sha256s": list(self.source_cluster_sha256s),
        })

@dataclass(frozen=True, slots=True)
class TheoryFormationTrace:
    synthesis_sha256: str
    policy_sha256: str
    source_discovery_sha256s: tuple[str, ...]
    source_cluster_sha256s: tuple[str, ...]
    source_relationship_sha256s: tuple[str, ...] = ()

    def __post_init__(self):
        object.__setattr__(self, "synthesis_sha256", _sha("synthesis_sha256", self.synthesis_sha256))
        object.__setattr__(self, "policy_sha256", _sha("policy_sha256", self.policy_sha256))
        for name in ("source_discovery_sha256s", "source_cluster_sha256s", "source_relationship_sha256s"):
            object.__setattr__(self, name, tuple(sorted({_sha(name, x) for x in getattr(self, name)})))
        if len(self.source_discovery_sha256s) < 2:
            raise ValidationError("formation trace requires at least two source discoveries.")
        if not self.source_cluster_sha256s:
            raise ValidationError("formation trace requires source clusters.")

    @property
    def trace_sha256(self):
        return sha256_json({
            "schema_version": "n3.0",
            "synthesis_sha256": self.synthesis_sha256,
            "policy_sha256": self.policy_sha256,
            "source_discovery_sha256s": list(self.source_discovery_sha256s),
            "source_cluster_sha256s": list(self.source_cluster_sha256s),
            "source_relationship_sha256s": list(self.source_relationship_sha256s),
        })

@dataclass(frozen=True, slots=True)
class FormedTheoryCandidate:
    formation_id: str
    theory_sha256: str
    explanatory_model_sha256: str
    claim_sha256s: tuple[str, ...]
    trace: TheoryFormationTrace
    explanatory_coverage: float
    formation_confidence: float

    def __post_init__(self):
        object.__setattr__(self, "formation_id", _text("formation_id", self.formation_id))
        object.__setattr__(self, "theory_sha256", _sha("theory_sha256", self.theory_sha256))
        object.__setattr__(self, "explanatory_model_sha256", _sha("explanatory_model_sha256", self.explanatory_model_sha256))
        claims = tuple(sorted({_sha("claim_sha256", x) for x in self.claim_sha256s}))
        if not claims:
            raise ValidationError("formed theory candidate requires explanatory claims.")
        object.__setattr__(self, "claim_sha256s", claims)
        if not isinstance(self.trace, TheoryFormationTrace):
            raise ValidationError("trace must be TheoryFormationTrace.")
        object.__setattr__(self, "explanatory_coverage", _unit("explanatory_coverage", self.explanatory_coverage))
        object.__setattr__(self, "formation_confidence", _unit("formation_confidence", self.formation_confidence))

    @property
    def formation_sha256(self):
        return sha256_json({
            "schema_version": "n3.0",
            "theory_sha256": self.theory_sha256,
            "explanatory_model_sha256": self.explanatory_model_sha256,
            "claim_sha256s": list(self.claim_sha256s),
            "trace_sha256": self.trace.trace_sha256,
            "explanatory_coverage": self.explanatory_coverage,
            "formation_confidence": self.formation_confidence,
        })

@dataclass(frozen=True, slots=True)
class TheoryFormationResult:
    result_id: str
    program_id: str
    program_sha256: str
    synthesis_sha256: str
    policy_sha256: str
    candidates: tuple[FormedTheoryCandidate, ...]
    claims: tuple[ExplanatoryClaim, ...]

    def __post_init__(self):
        object.__setattr__(self, "result_id", _text("result_id", self.result_id))
        object.__setattr__(self, "program_id", _text("program_id", self.program_id))
        object.__setattr__(self, "program_sha256", _sha("program_sha256", self.program_sha256))
        object.__setattr__(self, "synthesis_sha256", _sha("synthesis_sha256", self.synthesis_sha256))
        object.__setattr__(self, "policy_sha256", _sha("policy_sha256", self.policy_sha256))
        candidates = tuple(sorted(self.candidates, key=lambda x: x.formation_sha256))
        claims = tuple(sorted(self.claims, key=lambda x: x.claim_sha256))
        if not candidates or not claims:
            raise ValidationError("theory formation result requires candidates and claims.")
        known = {x.claim_sha256 for x in claims}
        if any(not set(x.claim_sha256s).issubset(known) for x in candidates):
            raise ValidationError("formed candidate references unknown explanatory claim.")
        object.__setattr__(self, "candidates", candidates)
        object.__setattr__(self, "claims", claims)

    @property
    def result_sha256(self):
        return sha256_json({
            "schema_version": "n3.0",
            "program_id": self.program_id,
            "program_sha256": self.program_sha256,
            "synthesis_sha256": self.synthesis_sha256,
            "policy_sha256": self.policy_sha256,
            "formation_sha256s": [x.formation_sha256 for x in self.candidates],
            "claim_sha256s": [x.claim_sha256 for x in self.claims],
        })

    def to_dict(self):
        return {"result_id": self.result_id, "result_sha256": self.result_sha256}
