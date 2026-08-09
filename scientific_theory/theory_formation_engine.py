from __future__ import annotations
from scientific_campaign.identity import sha256_json
from .contracts import (
    EvidenceRelation, ExplanatoryModel, MechanismRelation, PredictionKind,
    ScientificTheory, TheoryAssumption, TheoryEvidenceLink, TheoryMechanism,
    TheoryPrediction, TheoryProvenance, TheoryScope,
)
from .synthesis_contracts import (
    CrossDiscoveryKnowledgeSynthesis, CrossDiscoveryRelation, SynthesisClusterKind,
)
from .theory_formation_contracts import (
    ExplanatoryClaim, ExplanatoryClaimKind, FormedTheoryCandidate,
    FormationStrategy, TheoryFormationPolicy, TheoryFormationResult,
    TheoryFormationTrace,
)

class TheoryFormationEngine:
    def form(self, *, synthesis, policy=None, result_id=None):
        if not isinstance(synthesis, CrossDiscoveryKnowledgeSynthesis):
            raise TypeError("synthesis must be CrossDiscoveryKnowledgeSynthesis.")
        policy = TheoryFormationPolicy() if policy is None else policy
        if not isinstance(policy, TheoryFormationPolicy):
            raise TypeError("policy must be TheoryFormationPolicy.")

        eligible = tuple(
            c for c in synthesis.clusters
            if c.coherence >= policy.minimum_cluster_coherence
            and len(c.member_discovery_sha256s) >= policy.minimum_discovery_support
        )
        mechanisms = tuple(c for c in eligible if c.kind is SynthesisClusterKind.MECHANISM)
        if policy.require_mechanism_cluster and not mechanisms:
            raise ValueError("theory formation requires at least one eligible mechanism cluster.")

        seeds = self._seeds(eligible, policy)
        theories, models, claims, formed = [], [], [], []

        for index, seed in enumerate(seeds[:policy.maximum_candidates], 1):
            members = tuple(sorted(seed.member_discovery_sha256s))
            companions = tuple(
                c for c in eligible
                if c.cluster_sha256 != seed.cluster_sha256
                and tuple(sorted(c.member_discovery_sha256s)) == members
            )
            group = tuple(sorted((seed,) + companions, key=lambda x: x.cluster_sha256))
            cluster_hashes = tuple(c.cluster_sha256 for c in group)
            terms = tuple(sorted({t for c in group for t in c.shared_terms}))
            kind = (
                ExplanatoryClaimKind.MECHANISTIC
                if any(c.kind is SynthesisClusterKind.MECHANISM for c in group)
                else ExplanatoryClaimKind.STRUCTURAL
            )
            claim = ExplanatoryClaim(
                f"N3-CLAIM-{index}",
                kind,
                "The synthesized discoveries are jointly explained by a common "
                "cross-discovery structure involving " + ", ".join(terms) + ".",
                members,
                cluster_hashes,
            )
            claims.append(claim)

            refs = tuple(r for r in synthesis.discoveries if r.discovery_sha256 in members)
            graphs = tuple(sorted({r.provenance_graph_sha256 for r in refs}))
            domains = tuple(sorted({r.domain for r in refs}))
            metric_terms = tuple(sorted({m for r in refs for m in r.metric_ids}))
            mech_terms = tuple(sorted({t for c in group if c.kind is SynthesisClusterKind.MECHANISM for t in c.shared_terms}))

            assumption = TheoryAssumption(
                f"N3-ASSUMPTION-{index}",
                "The synthesized discovery artifacts are comparable within their "
                "preserved provenance and declared scope.",
                True,
                members,
            )
            mechanism = TheoryMechanism(
                f"N3-MECHANISM-{index}",
                "A shared synthesized mechanism links the supported discoveries.",
                MechanismRelation.CONSTRAINS,
                metric_terms or ("synthesized-evidence",),
                mech_terms or ("cross-discovery-structure",),
            )
            prediction = TheoryPrediction(
                f"N3-PREDICTION-{index}",
                "A held-out discovery within the declared scope should exhibit the "
                "same synthesized cross-discovery structure.",
                metric_terms[0] if metric_terms else "cross_discovery_consistency",
                PredictionKind.NOVEL,
                members,
                (),
                "The theory is challenged if a held-out discovery within scope "
                "fails the synthesized structural relation.",
            )
            evidence_links = tuple(
                TheoryEvidenceLink(
                    f"N3-EVIDENCE-{index}-{j}",
                    digest,
                    EvidenceRelation.SUPPORTS,
                    min(1.0, sum(c.coherence for c in group) / len(group)),
                    1.0,
                    graphs[min(j - 1, len(graphs) - 1)],
                )
                for j, digest in enumerate(members, 1)
            )
            theory = ScientificTheory(
                f"N3-THEORY-{index}",
                "Synthesized " + ("/".join(mech_terms) if mech_terms else "cross-discovery") + " theory",
                claim.statement,
                TheoryScope(domains[0] if len(domains) == 1 else "cross-domain"),
                (assumption,),
                (mechanism,),
                (prediction,),
                evidence_links,
                TheoryProvenance(members, (synthesis.synthesis_sha256,), graphs),
            )
            coverage = len(members) / len(synthesis.discoveries)
            model = ExplanatoryModel(
                f"N3-MODEL-{index}",
                theory.theory_sha256,
                members,
                coverage,
                max(0.0, 1.0 - 0.10 * max(0, len(group) - 1)),
            )
            rels = tuple(sorted(
                r.relationship_sha256 for r in synthesis.relationships
                if r.left_discovery_sha256 in members
                and r.right_discovery_sha256 in members
                and r.relation is not CrossDiscoveryRelation.INDEPENDENT
            ))
            trace = TheoryFormationTrace(
                synthesis.synthesis_sha256, policy.policy_sha256,
                members, cluster_hashes, rels,
            )
            confidence = min(
                1.0,
                0.5 * (sum(c.coherence for c in group) / len(group))
                + 0.5 * coverage,
            )
            formed.append(FormedTheoryCandidate(
                f"N3-FORMATION-{index}", theory.theory_sha256, model.model_sha256,
                (claim.claim_sha256,), trace, coverage, confidence,
            ))
            theories.append(theory)
            models.append(model)

        if not formed:
            raise ValueError("no theory candidates satisfied the formation policy.")

        rid = (
            result_id.strip()
            if isinstance(result_id, str) and result_id.strip()
            else "N3-RESULT-" + sha256_json({
                "synthesis_sha256": synthesis.synthesis_sha256,
                "policy_sha256": policy.policy_sha256,
            })[:20].upper()
        )
        result = TheoryFormationResult(
            rid, synthesis.program_id, synthesis.program_sha256,
            synthesis.synthesis_sha256, policy.policy_sha256,
            tuple(formed), tuple(claims),
        )
        return tuple(theories), tuple(models), result

    def _seeds(self, eligible, policy):
        if policy.strategy is FormationStrategy.MECHANISM_FIRST:
            seeds = [c for c in eligible if c.kind is SynthesisClusterKind.MECHANISM]
        elif policy.strategy is FormationStrategy.SCOPE_FIRST:
            seeds = [c for c in eligible if c.kind is SynthesisClusterKind.SCOPE]
        elif policy.strategy is FormationStrategy.EVIDENCE_FIRST:
            seeds = [c for c in eligible if c.kind is SynthesisClusterKind.EVIDENCE]
        else:
            seeds = list(eligible)

        unique = {}
        for seed in seeds:
            key = tuple(sorted(seed.member_discovery_sha256s))
            unique.setdefault(key, seed)
        return tuple(sorted(unique.values(), key=lambda x: x.cluster_sha256))
