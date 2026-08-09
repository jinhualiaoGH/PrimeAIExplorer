from __future__ import annotations
from dataclasses import dataclass
from enum import Enum
import math
from typing import Any
from kernel.exceptions import ValidationError
from scientific_campaign.identity import sha256_json

def _text(n,v):
    if not isinstance(v,str) or not v.strip(): raise ValidationError(f"{n} must be a non-empty string.")
    return v.strip()
def _sha(n,v):
    v=_text(n,v).lower()
    if len(v)!=64 or any(c not in '0123456789abcdef' for c in v): raise ValidationError(f"{n} must be a 64-character hexadecimal digest.")
    return v
def _unit(n,v):
    if isinstance(v,bool) or not isinstance(v,(int,float)): raise ValidationError(f"{n} must be numeric.")
    v=float(v)
    if not math.isfinite(v) or not 0.0<=v<=1.0: raise ValidationError(f"{n} must be between 0.0 and 1.0.")
    return v

class CrossDiscoveryRelation(str,Enum):
    REINFORCING='reinforcing'; COMPLEMENTARY='complementary'; CONTRADICTORY='contradictory'; SHARED_MECHANISM='shared_mechanism'; SHARED_SCOPE='shared_scope'; INDEPENDENT='independent'
class SynthesisClusterKind(str,Enum):
    EVIDENCE='evidence'; MECHANISM='mechanism'; SCOPE='scope'; TENSION='tension'

@dataclass(frozen=True,slots=True)
class DiscoveryKnowledgeRef:
    discovery_id:str; discovery_sha256:str; provenance_graph_sha256:str; domain:str; metric_ids:tuple[str,...]; mechanism_terms:tuple[str,...]=(); scope_terms:tuple[str,...]=()
    def __post_init__(self):
        object.__setattr__(self,'discovery_id',_text('discovery_id',self.discovery_id)); object.__setattr__(self,'discovery_sha256',_sha('discovery_sha256',self.discovery_sha256)); object.__setattr__(self,'provenance_graph_sha256',_sha('provenance_graph_sha256',self.provenance_graph_sha256)); object.__setattr__(self,'domain',_text('domain',self.domain))
        m=tuple(sorted({_text('metric_id',x) for x in self.metric_ids}));
        if not m: raise ValidationError('discovery knowledge reference requires metric IDs.')
        object.__setattr__(self,'metric_ids',m); object.__setattr__(self,'mechanism_terms',tuple(sorted({_text('mechanism_term',x) for x in self.mechanism_terms}))); object.__setattr__(self,'scope_terms',tuple(sorted({_text('scope_term',x) for x in self.scope_terms})))
    def identity_payload(self): return {'schema_version':'n2.0','discovery_sha256':self.discovery_sha256,'provenance_graph_sha256':self.provenance_graph_sha256,'domain':self.domain,'metric_ids':list(self.metric_ids),'mechanism_terms':list(self.mechanism_terms),'scope_terms':list(self.scope_terms)}
    @property
    def knowledge_ref_sha256(self): return sha256_json(self.identity_payload())

@dataclass(frozen=True,slots=True)
class CrossDiscoveryRelationship:
    relationship_id:str; left_discovery_sha256:str; right_discovery_sha256:str; relation:CrossDiscoveryRelation; strength:float; shared_metric_ids:tuple[str,...]=(); shared_terms:tuple[str,...]=()
    def __post_init__(self):
        object.__setattr__(self,'relationship_id',_text('relationship_id',self.relationship_id)); a=_sha('left_discovery_sha256',self.left_discovery_sha256); b=_sha('right_discovery_sha256',self.right_discovery_sha256)
        if a==b: raise ValidationError('cross-discovery relationship requires distinct discoveries.')
        a,b=sorted((a,b)); object.__setattr__(self,'left_discovery_sha256',a); object.__setattr__(self,'right_discovery_sha256',b)
        if not isinstance(self.relation,CrossDiscoveryRelation): raise ValidationError('relation must be CrossDiscoveryRelation.')
        sm=tuple(sorted({_text('shared_metric_id',x) for x in self.shared_metric_ids})); st=tuple(sorted({_text('shared_term',x) for x in self.shared_terms}))
        if self.relation in (CrossDiscoveryRelation.REINFORCING,CrossDiscoveryRelation.COMPLEMENTARY,CrossDiscoveryRelation.SHARED_MECHANISM,CrossDiscoveryRelation.SHARED_SCOPE) and not sm and not st: raise ValidationError('positive relationship requires shared scientific content.')
        object.__setattr__(self,'strength',_unit('strength',self.strength)); object.__setattr__(self,'shared_metric_ids',sm); object.__setattr__(self,'shared_terms',st)
    def identity_payload(self): return {'schema_version':'n2.0','left_discovery_sha256':self.left_discovery_sha256,'right_discovery_sha256':self.right_discovery_sha256,'relation':self.relation.value,'strength':self.strength,'shared_metric_ids':list(self.shared_metric_ids),'shared_terms':list(self.shared_terms)}
    @property
    def relationship_sha256(self): return sha256_json(self.identity_payload())

@dataclass(frozen=True,slots=True)
class SynthesisCluster:
    cluster_id:str; kind:SynthesisClusterKind; member_discovery_sha256s:tuple[str,...]; shared_terms:tuple[str,...]; coherence:float
    def __post_init__(self):
        object.__setattr__(self,'cluster_id',_text('cluster_id',self.cluster_id))
        if not isinstance(self.kind,SynthesisClusterKind): raise ValidationError('kind must be SynthesisClusterKind.')
        mem=tuple(sorted({_sha('member_discovery_sha256',x) for x in self.member_discovery_sha256s})); terms=tuple(sorted({_text('shared_term',x) for x in self.shared_terms}))
        if len(mem)<2: raise ValidationError('synthesis cluster requires at least two discoveries.')
        if not terms: raise ValidationError('synthesis cluster requires shared terms.')
        object.__setattr__(self,'member_discovery_sha256s',mem); object.__setattr__(self,'shared_terms',terms); object.__setattr__(self,'coherence',_unit('coherence',self.coherence))
    def identity_payload(self): return {'schema_version':'n2.0','kind':self.kind.value,'member_discovery_sha256s':list(self.member_discovery_sha256s),'shared_terms':list(self.shared_terms),'coherence':self.coherence}
    @property
    def cluster_sha256(self): return sha256_json(self.identity_payload())

@dataclass(frozen=True,slots=True)
class CrossDiscoverySynthesisPolicy:
    minimum_relationship_strength:float=.25; minimum_cluster_coherence:float=.50; include_independent_relations:bool=True
    def __post_init__(self):
        object.__setattr__(self,'minimum_relationship_strength',_unit('minimum_relationship_strength',self.minimum_relationship_strength)); object.__setattr__(self,'minimum_cluster_coherence',_unit('minimum_cluster_coherence',self.minimum_cluster_coherence)); object.__setattr__(self,'include_independent_relations',bool(self.include_independent_relations))
    def to_dict(self): return {'minimum_relationship_strength':self.minimum_relationship_strength,'minimum_cluster_coherence':self.minimum_cluster_coherence,'include_independent_relations':self.include_independent_relations}
    @property
    def policy_sha256(self): return sha256_json({'schema_version':'n2.0',**self.to_dict()})

@dataclass(frozen=True,slots=True)
class CrossDiscoveryKnowledgeSynthesis:
    synthesis_id:str; program_id:str; program_sha256:str; policy_sha256:str; discoveries:tuple[DiscoveryKnowledgeRef,...]; relationships:tuple[CrossDiscoveryRelationship,...]; clusters:tuple[SynthesisCluster,...]
    def __post_init__(self):
        object.__setattr__(self,'synthesis_id',_text('synthesis_id',self.synthesis_id)); object.__setattr__(self,'program_id',_text('program_id',self.program_id)); object.__setattr__(self,'program_sha256',_sha('program_sha256',self.program_sha256)); object.__setattr__(self,'policy_sha256',_sha('policy_sha256',self.policy_sha256))
        d=tuple(sorted(self.discoveries,key=lambda x:x.knowledge_ref_sha256)); r=tuple(sorted(self.relationships,key=lambda x:x.relationship_sha256)); c=tuple(sorted(self.clusters,key=lambda x:x.cluster_sha256))
        if len(d)<2: raise ValidationError('cross-discovery synthesis requires at least two discoveries.')
        if any(not isinstance(x,DiscoveryKnowledgeRef) for x in d): raise ValidationError('discoveries must contain DiscoveryKnowledgeRef values.')
        if any(not isinstance(x,CrossDiscoveryRelationship) for x in r): raise ValidationError('relationships must contain CrossDiscoveryRelationship values.')
        if any(not isinstance(x,SynthesisCluster) for x in c): raise ValidationError('clusters must contain SynthesisCluster values.')
        hs=[x.discovery_sha256 for x in d]
        if len(hs)!=len(set(hs)): raise ValidationError('cross-discovery synthesis contains duplicate discovery identities.')
        object.__setattr__(self,'discoveries',d); object.__setattr__(self,'relationships',r); object.__setattr__(self,'clusters',c)
    def identity_payload(self): return {'schema_version':'n2.0','program_id':self.program_id,'program_sha256':self.program_sha256,'policy_sha256':self.policy_sha256,'knowledge_ref_sha256s':[x.knowledge_ref_sha256 for x in self.discoveries],'relationship_sha256s':[x.relationship_sha256 for x in self.relationships],'cluster_sha256s':[x.cluster_sha256 for x in self.clusters]}
    @property
    def synthesis_sha256(self): return sha256_json(self.identity_payload())
    def to_dict(self):
        p=self.identity_payload(); p['synthesis_id']=self.synthesis_id; p['synthesis_sha256']=self.synthesis_sha256; return p
