from dataclasses import replace
import pytest, scientific_theory
from kernel.exceptions import ValidationError
from scientific_theory import *

def discovery(discovery_id='D1',digest='1',domain='prime-gap',metrics=('gap_js',),mechanisms=('structural-constraint',),scopes=('cross-scale',)):
    return DiscoveryKnowledgeRef(discovery_id,digest*64,'a'*64,domain,tuple(metrics),tuple(mechanisms),tuple(scopes))
def discoveries():
    return (discovery('D1','1',metrics=('gap_js','wasserstein'),mechanisms=('structural-constraint',),scopes=('cross-scale',)),discovery('D2','2',metrics=('gap_js',),mechanisms=('structural-constraint',),scopes=('cross-scale','normalized')),discovery('D3','3',domain='information-theory',metrics=('entropy',),mechanisms=('information-compression',),scopes=('local-window',)))
def synthesis(policy=None,synthesis_id=None): return CrossDiscoverySynthesisEngine().synthesize(program_id='PROGRAM-N2',program_sha256='f'*64,discoveries=discoveries(),policy=policy,synthesis_id=synthesis_id)

def test_public_api(): validate_n2_public_api(scientific_theory)
def test_discovery_ref_sha(): assert len(discovery().knowledge_ref_sha256)==64
def test_discovery_requires_metric():
    with pytest.raises(ValidationError): discovery(metrics=())
def test_discovery_id_not_identity(): assert discovery('A').knowledge_ref_sha256==discovery('B').knowledge_ref_sha256
def test_discovery_metric_order_invariant(): assert discovery(metrics=('a','b')).knowledge_ref_sha256==discovery(metrics=('b','a')).knowledge_ref_sha256
def test_relationship_sha(): assert len(CrossDiscoveryRelationship('R','1'*64,'2'*64,CrossDiscoveryRelation.REINFORCING,.5,('m',),()).relationship_sha256)==64
def test_relationship_orientation_invariant():
    a=CrossDiscoveryRelationship('A','1'*64,'2'*64,CrossDiscoveryRelation.REINFORCING,.5,('m',),()); b=CrossDiscoveryRelationship('B','2'*64,'1'*64,CrossDiscoveryRelation.REINFORCING,.5,('m',),()); assert a.relationship_sha256==b.relationship_sha256
def test_relationship_rejects_self():
    with pytest.raises(ValidationError): CrossDiscoveryRelationship('R','1'*64,'1'*64,CrossDiscoveryRelation.INDEPENDENT,.1)
def test_positive_relationship_requires_content():
    with pytest.raises(ValidationError): CrossDiscoveryRelationship('R','1'*64,'2'*64,CrossDiscoveryRelation.REINFORCING,.5)
def test_cluster_sha(): assert len(SynthesisCluster('C',SynthesisClusterKind.MECHANISM,('1'*64,'2'*64),('x',),.8).cluster_sha256)==64
def test_cluster_requires_two_members():
    with pytest.raises(ValidationError): SynthesisCluster('C',SynthesisClusterKind.EVIDENCE,('1'*64,),('m',),.8)
def test_cluster_requires_terms():
    with pytest.raises(ValidationError): SynthesisCluster('C',SynthesisClusterKind.EVIDENCE,('1'*64,'2'*64),(),.8)
def test_policy_sha(): assert len(CrossDiscoverySynthesisPolicy().policy_sha256)==64
def test_policy_bounds():
    with pytest.raises(ValidationError): CrossDiscoverySynthesisPolicy(minimum_relationship_strength=1.1)
def test_synthesis_created(): assert isinstance(synthesis(),CrossDiscoveryKnowledgeSynthesis)
def test_synthesis_sha(): assert len(synthesis().synthesis_sha256)==64
def test_three_discoveries(): assert len(synthesis().discoveries)==3
def test_shared_mechanism_detected(): assert any(x.relation is CrossDiscoveryRelation.SHARED_MECHANISM for x in synthesis().relationships)
def test_independent_detected_default(): assert any(x.relation is CrossDiscoveryRelation.INDEPENDENT for x in synthesis().relationships)
def test_independent_can_be_excluded(): assert all(x.relation is not CrossDiscoveryRelation.INDEPENDENT for x in synthesis(CrossDiscoverySynthesisPolicy(include_independent_relations=False)).relationships)
def test_mechanism_cluster_detected(): assert any(x.kind is SynthesisClusterKind.MECHANISM for x in synthesis().clusters)
def test_scope_cluster_detected(): assert any(x.kind is SynthesisClusterKind.SCOPE for x in synthesis().clusters)
def test_evidence_cluster_detected(): assert any(x.kind is SynthesisClusterKind.EVIDENCE for x in synthesis().clusters)
def test_high_cluster_threshold_removes_clusters(): assert len(synthesis(CrossDiscoverySynthesisPolicy(minimum_cluster_coherence=.99)).clusters)==0
def test_high_relationship_threshold_filters(): assert len(synthesis(CrossDiscoverySynthesisPolicy(minimum_relationship_strength=.9)).relationships)<=len(synthesis().relationships)
def test_requires_two_discoveries():
    with pytest.raises(ValidationError): CrossDiscoverySynthesisEngine().synthesize(program_id='P',program_sha256='f'*64,discoveries=(discovery(),))
def test_bad_policy_rejected():
    with pytest.raises(ValidationError): CrossDiscoverySynthesisEngine().synthesize(program_id='P',program_sha256='f'*64,discoveries=discoveries(),policy='bad')
def test_custom_id_not_identity(): assert synthesis(synthesis_id='A').synthesis_sha256==synthesis(synthesis_id='B').synthesis_sha256
def test_input_order_invariant():
    d=discoveries(); a=CrossDiscoverySynthesisEngine().synthesize(program_id='P',program_sha256='f'*64,discoveries=d); b=CrossDiscoverySynthesisEngine().synthesize(program_id='P',program_sha256='f'*64,discoveries=tuple(reversed(d))); assert a.synthesis_sha256==b.synthesis_sha256
def test_duplicate_discovery_identity_rejected():
    d1=discovery('A','1'); d2=replace(d1,discovery_id='B')
    with pytest.raises(ValidationError): CrossDiscoverySynthesisEngine().synthesize(program_id='P',program_sha256='f'*64,discoveries=(d1,d2))
def test_validate_synthesis(): validate_cross_discovery_synthesis(synthesis())
def test_unknown_relationship_rejected():
    s=synthesis(); rel=CrossDiscoveryRelationship('BAD','4'*64,s.discoveries[0].discovery_sha256,CrossDiscoveryRelation.INDEPENDENT,.1); bad=replace(s,relationships=s.relationships+(rel,))
    with pytest.raises(ValidationError): validate_cross_discovery_synthesis(bad)
def test_unknown_cluster_member_rejected():
    s=synthesis(); c=SynthesisCluster('BAD',SynthesisClusterKind.EVIDENCE,(s.discoveries[0].discovery_sha256,'4'*64),('m',),.8); bad=replace(s,clusters=s.clusters+(c,))
    with pytest.raises(ValidationError): validate_cross_discovery_synthesis(bad)
def test_relationship_pair_unique():
    s=synthesis(); dup=replace(s.relationships[0],relationship_id='DUP'); bad=replace(s,relationships=s.relationships+(dup,))
    with pytest.raises(ValidationError): validate_cross_discovery_synthesis(bad)
def test_policy_change_changes_identity(): assert synthesis().synthesis_sha256!=synthesis(CrossDiscoverySynthesisPolicy(minimum_relationship_strength=.3)).synthesis_sha256
def test_program_change_changes_identity():
    a=synthesis(); b=CrossDiscoverySynthesisEngine().synthesize(program_id='OTHER',program_sha256='e'*64,discoveries=discoveries()); assert a.synthesis_sha256!=b.synthesis_sha256
def test_to_dict_contains_sha():
    s=synthesis(); assert s.to_dict()['synthesis_sha256']==s.synthesis_sha256
def test_relationship_id_not_identity():
    r=synthesis().relationships[0]; assert r.relationship_sha256==replace(r,relationship_id='OTHER').relationship_sha256
def test_cluster_id_not_identity():
    c=synthesis().clusters[0]; assert c.cluster_sha256==replace(c,cluster_id='OTHER').cluster_sha256
def test_nonmutation():
    d=discoveries(); before=tuple(x.knowledge_ref_sha256 for x in d); CrossDiscoverySynthesisEngine().synthesize(program_id='P',program_sha256='f'*64,discoveries=d); assert before==tuple(x.knowledge_ref_sha256 for x in d)
def test_synthesis_deterministic_replay(): assert synthesis().synthesis_sha256==synthesis().synthesis_sha256
def test_relationship_deterministic_replay(): assert tuple(x.relationship_sha256 for x in synthesis().relationships)==tuple(x.relationship_sha256 for x in synthesis().relationships)
def test_cluster_deterministic_replay(): assert tuple(x.cluster_sha256 for x in synthesis().clusters)==tuple(x.cluster_sha256 for x in synthesis().clusters)
