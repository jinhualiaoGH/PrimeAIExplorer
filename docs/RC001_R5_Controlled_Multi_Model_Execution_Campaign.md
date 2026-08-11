# RC001 R5 — Controlled Multi-Model Execution Campaign

R5 freezes what a model says before any R4 hidden target is revealed.

## Core policy

- consume only the frozen R4 public blinded cases;
- preserve exact model identity and decoding metadata;
- preserve the exact prompt presented to the model;
- preserve the raw response exactly;
- do not repair scientific answers;
- do not automatically retry merely because output is malformed;
- seal responses before target reveal;
- use the same R4 public cases across model families.

## Rollout

R5 starts with one model and five cases. After acquisition/sealing is audited,
expand to the canonical 100-case execution, then repeat for additional model
identities.

## GitHub policy

R5 development is local-first. Routine iterations stay local. GitHub
synchronization occurs only at explicitly approved major audited milestones.
