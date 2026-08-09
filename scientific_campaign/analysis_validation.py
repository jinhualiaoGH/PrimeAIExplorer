from kernel.exceptions import ValidationError
from comparative_science import ComparativeStudyDefinition,ExperimentalMatrix
from .observation_adapter import CampaignObservationBatch

def validate_k6_input_provenance(*,study,matrix,observation_batch):
    if not isinstance(study,ComparativeStudyDefinition): raise ValidationError('study must be ComparativeStudyDefinition.')
    if not isinstance(matrix,ExperimentalMatrix): raise ValidationError('matrix must be ExperimentalMatrix.')
    if not isinstance(observation_batch,CampaignObservationBatch): raise ValidationError('observation_batch must be CampaignObservationBatch.')
    checks=((matrix.study_id,study.study_id,'J2/J1 study ID'),(matrix.study_sha256,study.study_sha256,'J2/J1 study SHA'),(observation_batch.study_id,study.study_id,'K5/J1 study ID'),(observation_batch.study_sha256,study.study_sha256,'K5/J1 study SHA'),(observation_batch.matrix_id,matrix.matrix_id,'K5/J2 matrix ID'),(observation_batch.matrix_sha256,matrix.matrix_sha256,'K5/J2 matrix SHA'))
    for a,b,label in checks:
        if a!=b: raise ValidationError(f'K6 provenance failure: {label} mismatch.')
    if not observation_batch.observations: raise ValidationError('K6 requires at least one K5 observation.')

def validate_k6_report_chain(*,statistics_report,inference_report,ranking_report,discovery_report):
    stats=getattr(statistics_report,'report_sha256',None); infer=getattr(inference_report,'report_sha256',None); rank=getattr(ranking_report,'report_sha256',None); disc=getattr(discovery_report,'report_sha256',None)
    if not all(isinstance(x,str) and len(x)==64 for x in (stats,infer,rank,disc)): raise ValidationError('K6 scientific reports must expose report_sha256.')
    checks=((getattr(inference_report,'statistics_report_sha256',None),stats,'J4/J3'),(getattr(ranking_report,'statistics_report_sha256',None),stats,'J5/J3'),(getattr(ranking_report,'inference_report_sha256',None),infer,'J5/J4'),(getattr(discovery_report,'statistics_report_sha256',None),stats,'J6/J3'),(getattr(discovery_report,'ranking_report_sha256',None),rank,'J6/J5'))
    for actual,expected,label in checks:
        if actual is not None and actual!=expected: raise ValidationError(f'K6 {label} provenance mismatch.')
