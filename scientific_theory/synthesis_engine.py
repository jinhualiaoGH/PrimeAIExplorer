from itertools import combinations
from kernel.exceptions import ValidationError
from scientific_campaign.identity import sha256_json
from .synthesis_contracts import *
from .synthesis_validation import validate_cross_discovery_synthesis

class CrossDiscoverySynthesisEngine:
    def synthesize(
        self,
        *,
        program_id,
        program_sha256,
        discoveries,
        policy=None,
        synthesis_id=None,
    ):
        discoveries = tuple(discoveries)

        if len(discoveries) < 2:
            raise ValidationError(
                "cross-discovery synthesis requires at least two discoveries."
            )

        if any(
            not isinstance(item, DiscoveryKnowledgeRef)
            for item in discoveries
        ):
            raise ValidationError(
                "discoveries must contain DiscoveryKnowledgeRef values."
            )

        policy = (
            CrossDiscoverySynthesisPolicy()
            if policy is None
            else policy
        )

        if not isinstance(
            policy,
            CrossDiscoverySynthesisPolicy,
        ):
            raise ValidationError(
                "policy must be CrossDiscoverySynthesisPolicy."
            )

        ordered = tuple(
            sorted(
                discoveries,
                key=lambda item: item.discovery_sha256,
            )
        )

        relationships = []

        for left, right in combinations(ordered, 2):
            shared_metrics = tuple(
                sorted(
                    set(left.metric_ids)
                    & set(right.metric_ids)
                )
            )

            shared_mechanisms = tuple(
                sorted(
                    set(left.mechanism_terms)
                    & set(right.mechanism_terms)
                )
            )

            shared_scopes = tuple(
                sorted(
                    set(left.scope_terms)
                    & set(right.scope_terms)
                )
            )

            same_domain = left.domain == right.domain

            if shared_mechanisms:
                relation = (
                    CrossDiscoveryRelation.SHARED_MECHANISM
                )
                shared_terms = shared_mechanisms
                strength = min(
                    1.0,
                    0.55
                    + 0.15 * len(shared_mechanisms)
                    + 0.10 * len(shared_metrics),
                )

            elif shared_scopes:
                relation = CrossDiscoveryRelation.SHARED_SCOPE
                shared_terms = shared_scopes
                strength = min(
                    1.0,
                    0.45
                    + 0.15 * len(shared_scopes)
                    + 0.10 * len(shared_metrics),
                )

            elif same_domain and shared_metrics:
                relation = CrossDiscoveryRelation.REINFORCING
                shared_terms = ()
                strength = min(
                    1.0,
                    0.40
                    + 0.15 * len(shared_metrics),
                )

            elif same_domain:
                relation = CrossDiscoveryRelation.COMPLEMENTARY
                shared_terms = (left.domain,)
                strength = 0.35

            else:
                relation = CrossDiscoveryRelation.INDEPENDENT
                shared_terms = ()
                strength = 0.10

            if (
                relation
                is CrossDiscoveryRelation.INDEPENDENT
            ):
                if not policy.include_independent_relations:
                    continue

            elif (
                strength
                < policy.minimum_relationship_strength
            ):
                continue

            seed = {
                "left": left.discovery_sha256,
                "right": right.discovery_sha256,
                "relation": relation.value,
                "metrics": shared_metrics,
                "terms": shared_terms,
            }

            relationships.append(
                CrossDiscoveryRelationship(
                    "N2-REL-"
                    + sha256_json(seed)[:20].upper(),
                    left.discovery_sha256,
                    right.discovery_sha256,
                    relation,
                    strength,
                    shared_metrics,
                    shared_terms,
                )
            )

        clusters = self._clusters(
            ordered,
            policy,
        )

        resolved_id = (
            synthesis_id.strip()
            if (
                isinstance(synthesis_id, str)
                and synthesis_id.strip()
            )
            else (
                "N2-SYNTHESIS-"
                + sha256_json(
                    {
                        "program_id": program_id,
                        "program_sha256":
                            program_sha256.lower(),
                        "policy_sha256":
                            policy.policy_sha256,
                        "discovery_sha256s": [
                            item.discovery_sha256
                            for item in ordered
                        ],
                    }
                )[:20].upper()
            )
        )

        synthesis = CrossDiscoveryKnowledgeSynthesis(
            resolved_id,
            program_id,
            program_sha256,
            policy.policy_sha256,
            ordered,
            tuple(relationships),
            clusters,
        )

        validate_cross_discovery_synthesis(
            synthesis
        )

        return synthesis

    def _clusters(self,discoveries,policy):
        out=[]; indexes=((SynthesisClusterKind.MECHANISM,'mechanism_terms',.75),(SynthesisClusterKind.SCOPE,'scope_terms',.65),(SynthesisClusterKind.EVIDENCE,'metric_ids',.60))
        for kind,attr,base in indexes:
            idx={}
            for d in discoveries:
                for term in getattr(d,attr): idx.setdefault(term,set()).add(d.discovery_sha256)
            for term,members in sorted(idx.items()):
                if len(members)<2: continue
                coherence=min(1.0,base+.05*(len(members)-2))
                if coherence<policy.minimum_cluster_coherence: continue
                seed={'kind':kind.value,'term':term,'members':sorted(members)}
                out.append(SynthesisCluster('N2-CLUSTER-'+sha256_json(seed)[:20].upper(),kind,tuple(members),(term,),coherence))
        return tuple(sorted(out,key=lambda x:x.cluster_sha256))
