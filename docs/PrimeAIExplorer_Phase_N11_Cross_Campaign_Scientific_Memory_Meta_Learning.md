# PrimeAIExplorer Phase N11 — Cross-Campaign Scientific Memory & Meta-Learning

## 1. Purpose

Phase N11 extends PrimeAIExplorer beyond a single N10 campaign by retaining structured
knowledge across many campaigns and deriving truth-neutral meta-learning signals that can
inform future N8 strategy and N10 orchestration.

N11 is scientific memory and meta-strategy infrastructure. It does not establish
scientific truth.

## 2. Architectural position

N1 — Scientific Theory / Explanatory Model Contracts  
N2 — Cross-Discovery Knowledge Synthesis  
N3 — Automated Theory Formation  
N4 — Theory Competition / Consistency / Falsifiability  
N5 — Automated Theory Refinement / Evolution  
N6 — Autonomous Theory Lifecycle  
N7 — Scientific Theory Portfolio & Population Dynamics  
N8 — Autonomous Scientific Experiment Strategy  
N9 — Governed Scientific Experiment Execution & Evidence Return  
N10 — Autonomous Scientific Campaign Orchestration & Evidence Feedback  
**N11 — Cross-Campaign Scientific Memory & Meta-Learning**

## 3. Core responsibilities

N11 provides:

1. immutable cross-campaign memory records;
2. campaign SHA and strategy SHA provenance;
3. campaign-level experiment/evidence/feedback/resource summaries;
4. validation and retirement states for memory;
5. information-yield metrics;
6. resource-efficiency metrics;
7. cross-campaign meta-learning signals;
8. reusable-pattern and repeated-failure signals;
9. deterministic meta-strategy recommendations;
10. preferred/avoid tag extraction;
11. preferred evidence-feedback route extraction;
12. explicit retired-memory governance;
13. append-only provenance event chains;
14. deterministic scientific-memory hashing;
15. public API and snapshot validation;
16. strict scientific-truth boundaries.

## 4. Memory semantics

Each campaign memory record retains:

- campaign id;
- campaign SHA-256;
- originating strategy SHA-256;
- experiment count;
- evidence-return count;
- feedback-route count;
- committed resource cost;
- theory feedback routes;
- campaign tags;
- metadata.

N11 stores summaries and provenance. It does not replace N10 campaign records.

## 5. Memory lifecycle

Campaign memory states are:

- `recorded`
- `validated`
- `retired`

Retirement prevents a campaign from influencing meta-learning by default. Explicit policy
may allow retired historical records to participate in retrospective analyses.

## 6. Meta-learning signals

N11 signal kinds are:

- `information_yield`
- `resource_efficiency`
- `theory_impact`
- `repeated_failure`
- `reusable_pattern`

Signals must be supported by a configurable minimum number of campaigns. This prevents a
single campaign from silently becoming a cross-campaign generalization.

## 7. Meta-strategy recommendation

N11 may deterministically summarize campaign history into recommendations containing:

- basis campaign ids;
- preferred tags;
- tags to avoid;
- preferred scientific feedback routes;
- rationale;
- recommendation SHA-256.

Campaigns are ranked using information yield followed by resource efficiency and a stable
campaign-id tie break.

The recommendation is an advisory planning artifact. N8 and N10 remain responsible for
actual experiment strategy and campaign orchestration.

## 8. Scientific truth boundary

N11 may state that a pattern was repeated, a campaign was resource efficient, or an
experimental strategy produced high evidence yield.

N11 must not state:

- a theory is true;
- a theory is proven;
- a theory is scientifically confirmed;
- a repeated campaign pattern establishes truth;
- a high-yield campaign validates a theory.

Cross-campaign consistency is evidence about workflow performance and scientific
informativeness, not proof of a theory.

## 9. Closed-loop role

The higher-order loop becomes:

N11 scientific memory/meta-strategy  
→ N8 experiment strategy  
→ N10 campaign orchestration  
→ N9 governed execution/evidence return  
→ N10 evidence routing  
→ N4/N5/N6/N7 theory reasoning  
→ completed N10 campaign  
→ N11 memory/meta-learning  
→ future N8/N10 decisions

## 10. Provenance

Each memory mutation appends an event containing:

- sequence;
- event kind;
- subject id;
- detail;
- parent-event SHA-256;
- event SHA-256.

The complete memory snapshot receives a deterministic SHA-256 seal.

## 11. Frozen N11 six-path boundary

The intended N11 release boundary is exactly:

- `docs/PrimeAIExplorer_Phase_N11_Cross_Campaign_Scientific_Memory_Meta_Learning.md`
- `scientific_theory/__init__.py`
- `scientific_theory/scientific_memory_contracts.py`
- `scientific_theory/scientific_memory_engine.py`
- `scientific_theory/scientific_memory_validation.py`
- `tests/test_phase_n11_cross_campaign_scientific_memory_meta_learning.py`

The installer script is temporary and must be removed before freeze.

## 12. Non-goals

N11 does not:

- execute experiments;
- replace N8 strategy selection;
- replace N9 execution governance;
- replace N10 campaign orchestration;
- interpret evidence as scientific truth;
- autonomously rewrite theories;
- bypass the N4–N7 theory governance layers.

A later phase may use N11 memory to adapt research priorities across domains or construct
long-horizon scientific programs.
