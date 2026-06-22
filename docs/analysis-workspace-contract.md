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

- Meta-attribute profile (Structurality, Continuity, Spatio-temporal, Density)
- Core signal identification
- Signal distribution (e.g., variance, frequency)
- Sparsity nature
- Noise and long-tail properties

This file must be generated dynamically based on the dataset's meta-attributes, as defined in `contracts/meta-attribute-contract.md`. Do not use rigid, domain-specific checklists.

### `03_quality_audit.md`

Contains:

- confirmed defects
- likely defects
- suspicious but unconfirmed issues
- structural inconsistency
- annotation or label risks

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
- **Information Bounding**: At what point does further analysis yield no new actionable information for the idea?

### `06_cross_dataset_generalization.md` (Optional, triggered only for multiple datasets)

Contains:

- **Covariate Shift**: How does the input distribution change across the datasets?
- **Concept Drift**: Do the target labels or core signals change meaning across the datasets?
- **Causal Invariance**: What structural or statistical properties remain strictly invariant across all datasets in the cluster?
- **Generalization Risk**: Is the data cluster diverse enough to support a generalizable research claim?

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
