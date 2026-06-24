# Analysis Workspace Contract

## Purpose

This document defines the standard workspace that an agent should create when performing dataset analysis before ideation.

The workspace name is always:

`data_analysis/`

The workspace is English-only and Markdown-only by default.

## Required Files

### `00_task_context.md`

Contains:

- user task
- intended research direction
- known constraints
- dataset type hypothesis

### `01_data_overview.md`

Contains:

- sample unit
- data modality
- schema overview
- dataset size
- field or annotation structure

### `02_data_characteristics.md`

Contains:

- Meta-attribute profile (`meta.{structurality, continuity, spatio_temporal, density, info_bound}` per `contracts/meta-attribute-contract.md §2.7`; use defined value domains; mark `unknown`+prerequisite if a judgment function cannot run)
- Core signal identification
- Signal distribution (e.g., variance, frequency) — each finding carries `raw_stat`, `method`, `confidence`/CI
- Sparsity nature — with `raw_stat` + `method`
- Noise and long-tail properties — with `raw_stat` + `method`
- Depth-mapping coverage (which §2.8 axes were `M`/`R`/`—` and the reason for each `—`)

This file must be generated dynamically based on the dataset's meta-attributes, as defined in `contracts/meta-attribute-contract.md`. Do not use rigid, domain-specific checklists.

### `03_quality_audit.md`

Contains:

- confirmed defects (with `severity`, `confidence`, `raw_stat`, `evidence`, `severity_reason`)
- likely defects (same fields)
- suspicious but unconfirmed issues (same fields)
- structural inconsistency
- annotation or label risks

Each finding must populate the five evidence fields defined in `ouroboros-quality-auditor.md` → Severity Levels. Findings without `raw_stat` are invalid.

### `04_idea_fit_reference.md`

Contains:

- where the dataset appears supportive
- where the dataset appears restrictive
- likely bottlenecks
- data-task mismatch risk

This file is a reference, not a decision memo.

### `05_boundaries_and_uncertainty.md`

Contains:

- uncertain assumptions
- missing evidence
- domain boundaries
- what must not be overclaimed
- **Information Bounding**: at what point does further analysis yield no new actionable information for the idea?
- **Stopping Rule record**: `stopping_rule.satisfied = true|false`, `reason = <bound_established|conclusion_stable|marginal_return_negative|prerequisite_missing>`, `residual_uncertainty = <list>` (per `ouroboros-boundary-guard.md` → Stopping Criterion). The workspace is not closable while `satisfied = false` unless a missing prerequisite is explicitly documented.

### `06_cross_dataset_generalization.md` (Conditional, only when §2.6 trigger fires)

Created only when the trigger criterion in `contracts/meta-attribute-contract.md §2.6` is met (≥2 datasets, internal partition axis, or explicit cross-dataset generalization claim). Otherwise this file is NOT created.

Contains:

- **Homology Tier**: `homogeneous` | `conditionally homogeneous` | `heterogeneous` (per contract §2.6)
- **Covariate Shift**: per-pair `ψ_or_KS` divergence + `significant_shift` flag at α=0.05
- **Concept Drift**: per-pair `Δ_perf`, `Δ_ece`, `drift_flag`
- **Causal Invariance**: `invariant_feature_set` + the falsification test used
- **Generalization Risk**: is the data cluster diverse enough to support a generalizable research claim?
- **Report fields**: `homology.tier`, `homology.pairs[].{pair_id, covariate_shift, concept_drift, invariant_set, confidence}`

### `final_reference_report.md`

Contains a concise synthesis of all previous files for downstream system consumption.

## Core Constraints

- Do not replace ideation with data analysis.
- Do not convert data limitations into categorical rejection of the idea.
- Do not call every unusual characteristic a defect.
- Do not claim dataset readiness without structural evidence.

## Writing Style

- use English
- prefer factual statements over persuasion
- distinguish confirmed findings from inferred ones
- keep the tone advisory
