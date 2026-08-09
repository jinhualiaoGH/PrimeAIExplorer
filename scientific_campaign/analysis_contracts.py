from __future__ import annotations
from dataclasses import dataclass
from typing import Any
from kernel.exceptions import ValidationError
from .identity import sha256_json

def _sha(name: str, value: str) -> str:
    if not isinstance(value,str): raise ValidationError(f"{name} must be SHA-256.")
    value=value.strip().lower()
    if len(value)!=64 or any(c not in "0123456789abcdef" for c in value):
        raise ValidationError(f"{name} must be a 64-character hexadecimal digest.")
    return value

@dataclass(frozen=True,slots=True)
class ComparativeAnalysisPolicy:
    bootstrap_resamples:int=500
    discovery_policy:Any|None=None
    require_hypothesis_evidence_stage:bool=True
    def __post_init__(self):
        if isinstance(self.bootstrap_resamples,bool) or not isinstance(self.bootstrap_resamples,int) or self.bootstrap_resamples<=0:
            raise ValidationError("bootstrap_resamples must be a positive integer.")
        object.__setattr__(self,'require_hypothesis_evidence_stage',bool(self.require_hypothesis_evidence_stage))

@dataclass(frozen=True,slots=True)
class HypothesisEvidenceStageResult:
    report_sha256:str
    payload:Any=None
    def __post_init__(self): object.__setattr__(self,'report_sha256',_sha('report_sha256',self.report_sha256))
    def to_dict(self): return {'schema_version':'k6.0','report_sha256':self.report_sha256}

@dataclass(frozen=True,slots=True)
class CampaignComparativeAnalysisResult:
    study_id:str; study_sha256:str; matrix_id:str; matrix_sha256:str
    campaign_sha256:str; graph_sha256:str; state_sha256:str; observation_batch_sha256:str
    statistics_report:Any; inference_report:Any; ranking_report:Any; discovery_report:Any
    hypothesis_evidence:HypothesisEvidenceStageResult|None
    def __post_init__(self):
        if not isinstance(self.study_id,str) or not self.study_id.strip(): raise ValidationError('study_id must be non-empty.')
        if not isinstance(self.matrix_id,str) or not self.matrix_id.strip(): raise ValidationError('matrix_id must be non-empty.')
        for n in ('study_sha256','matrix_sha256','campaign_sha256','graph_sha256','state_sha256','observation_batch_sha256'):
            object.__setattr__(self,n,_sha(n,getattr(self,n)))
        for n in ('statistics_report','inference_report','ranking_report','discovery_report'):
            _sha(f'{n}.report_sha256',getattr(getattr(self,n),'report_sha256',None))
        if self.hypothesis_evidence is not None and not isinstance(self.hypothesis_evidence,HypothesisEvidenceStageResult):
            raise ValidationError('hypothesis_evidence must be HypothesisEvidenceStageResult.')
    @property
    def statistics_report_sha256(self): return self.statistics_report.report_sha256
    @property
    def inference_report_sha256(self): return self.inference_report.report_sha256
    @property
    def ranking_report_sha256(self): return self.ranking_report.report_sha256
    @property
    def discovery_report_sha256(self): return self.discovery_report.report_sha256
    @property
    def hypothesis_evidence_sha256(self): return None if self.hypothesis_evidence is None else self.hypothesis_evidence.report_sha256
    def identity_payload(self):
        return {'schema_version':'k6.0','study_id':self.study_id,'study_sha256':self.study_sha256,'matrix_id':self.matrix_id,'matrix_sha256':self.matrix_sha256,'campaign_sha256':self.campaign_sha256,'graph_sha256':self.graph_sha256,'state_sha256':self.state_sha256,'observation_batch_sha256':self.observation_batch_sha256,'statistics_report_sha256':self.statistics_report_sha256,'inference_report_sha256':self.inference_report_sha256,'ranking_report_sha256':self.ranking_report_sha256,'discovery_report_sha256':self.discovery_report_sha256,'hypothesis_evidence_sha256':self.hypothesis_evidence_sha256}
    @property
    def pipeline_sha256(self): return sha256_json(self.identity_payload())
    def to_dict(self):
        p=self.identity_payload(); p['pipeline_sha256']=self.pipeline_sha256; return p
