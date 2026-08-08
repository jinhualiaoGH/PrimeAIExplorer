# PrimeAIExplorer Phase J2 — Model Cohort & Experimental Matrix Engine

## Purpose

J1 defines the comparative study. J2 deterministically expands that immutable
study definition into the full controlled experimental matrix without invoking
any AI provider.

The central transformation is:

    ComparativeStudyDefinition
              ↓
        Model cohort
              ×
        study axes
              ×
        repetitions
              ↓
      ExperimentalMatrix

This preserves a clean separation between scientific design and execution.

## Model cohort

`ModelCohort` provides a normalized, deterministic collection of model targets.

Properties:

- at least two targets,
- unique target IDs,
- deterministic ordering,
- deterministic cohort SHA-256.

## Matrix coordinates

`MatrixCoordinate` represents one point in study-axis space.

Examples:

    {"window_size": 8}
    {"window_size": 16, "temperature": 0.5}
    {}

The empty coordinate is valid for studies with no experimental axes.

Axis definitions are normalized by axis ID before Cartesian expansion.

## Experimental cells

Each `ExperimentalCell` binds:

- study ID,
- study SHA-256,
- one model target,
- one axis coordinate,
- one repetition number,
- controlled input identities,
- metric identities,
- task-family metadata.

Each cell has:

- deterministic cell ID,
- deterministic cell SHA-256.

No provider call is executed in J2.

## Matrix cardinality

For a study with:

- T targets,
- axis cardinalities A1 ... An,
- R repetitions,

J2 creates:

    cells = T × A1 × ... × An × R

If there are no axes:

    cells = T × R

## Comparison pairs

J2 materializes the pair topology declared by J1:

### all_pairs

For N targets:

    N(N - 1) / 2

comparison pairs.

### baseline

The declared baseline is compared against every other target.

### custom

Only explicitly declared pairs are materialized.

These are pair identities only. Statistical comparison belongs to J3/J4.

## Experimental matrix

`ExperimentalMatrix` contains:

- matrix ID,
- study identity,
- complete cell inventory,
- comparison-pair inventory,
- axis IDs,
- target IDs,
- repetition count,
- matrix SHA-256.

The generated matrix ID is deterministic unless a caller explicitly supplies
one.

## Matrix manifest

`ExperimentalMatrixManifest` provides a compact machine-readable identity for
the complete matrix:

- matrix ID,
- matrix SHA-256,
- study identity,
- cell count,
- comparison-pair count,
- axes,
- targets,
- repetitions,
- manifest SHA-256.

## Determinism contract

Logically equivalent J1 study definitions produce identical J2 matrices even
when target order or axis-definition order differs.

Changing a scientific factor such as:

- target cohort,
- axis value,
- repetition count,
- study input,
- metric,

changes the study identity and therefore the matrix/cell identities.

## Phase J roadmap

    J1 Comparative Study Contracts
       ↓
    J2 Model Cohort & Experimental Matrix Engine
       ↓
    J3 Cross-Model Comparative Statistics
       ↓
    J4 Statistical Significance & Uncertainty
       ↓
    J5 Behavioral Ranking & Pareto Analysis
       ↓
    J6 Pattern / Anomaly / Regime Discovery
       ↓
    J7 Scientific Hypothesis & Evidence Engine
       ↓
    J8 Comparative Science Observatory + Freeze

## Next stage

J3 should consume completed observations/results associated with J2 cells and
compute cross-model comparative statistics while preserving:

- study identity,
- matrix identity,
- cell identity,
- target identity,
- axis coordinate,
- repetition provenance,
- metric semantics.
