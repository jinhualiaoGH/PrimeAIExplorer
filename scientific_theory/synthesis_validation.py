from kernel.exceptions import ValidationError
from .synthesis_contracts import CrossDiscoveryKnowledgeSynthesis,CrossDiscoveryRelation

def validate_cross_discovery_synthesis(synthesis):
    if not isinstance(synthesis,CrossDiscoveryKnowledgeSynthesis): raise ValidationError('synthesis must be CrossDiscoveryKnowledgeSynthesis.')
    known={x.discovery_sha256 for x in synthesis.discoveries}; pairs=set()
    for r in synthesis.relationships:
        if r.left_discovery_sha256 not in known: raise ValidationError('relationship references unknown left discovery.')
        if r.right_discovery_sha256 not in known: raise ValidationError('relationship references unknown right discovery.')
        pair=(r.left_discovery_sha256,r.right_discovery_sha256)
        if pair in pairs: raise ValidationError('synthesis contains multiple relationships for the same discovery pair.')
        pairs.add(pair)
    for c in synthesis.clusters:
        if not set(c.member_discovery_sha256s).issubset(known): raise ValidationError('cluster references unknown discovery.')

def validate_n2_public_api(module):
    required=('CrossDiscoveryKnowledgeSynthesis','CrossDiscoveryRelation','CrossDiscoveryRelationship','CrossDiscoverySynthesisEngine','CrossDiscoverySynthesisPolicy','DiscoveryKnowledgeRef','SynthesisCluster','SynthesisClusterKind','validate_cross_discovery_synthesis','validate_n2_public_api')
    for name in required:
        if not hasattr(module,name): raise ValidationError(f'scientific_theory public API missing {name}.')
    missing=set(required)-set(getattr(module,'__all__',()))
    if missing: raise ValidationError('scientific_theory __all__ missing: '+', '.join(sorted(missing)))
