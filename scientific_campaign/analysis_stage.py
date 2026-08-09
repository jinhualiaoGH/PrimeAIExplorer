from __future__ import annotations
from typing import Protocol,runtime_checkable
from kernel.exceptions import ValidationError
from .analysis_contracts import HypothesisEvidenceStageResult

@runtime_checkable
class HypothesisEvidenceStage(Protocol):
    def build(self,*,study,matrix,observations,statistics_report,inference_report,ranking_report,discovery_report)->HypothesisEvidenceStageResult: ...

class CallableHypothesisEvidenceStage:
    def __init__(self,fn):
        if not callable(fn): raise ValidationError('hypothesis/evidence stage callable is required.')
        self._fn=fn
    def build(self,**kwargs):
        result=self._fn(**kwargs)
        if not isinstance(result,HypothesisEvidenceStageResult):
            raise ValidationError('hypothesis/evidence stage must return HypothesisEvidenceStageResult.')
        return result
