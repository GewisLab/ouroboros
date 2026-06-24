---
name: ouroboros-pre-idea-analysis
type: reference-skill
role: pre-idea-analysis
---

# Ouroboros Pre-Idea Analysis

## Use When

Use this skill when a dataset should be inspected before a research idea is trusted, expanded, or prioritized.

Typical prompts:

- "Analyze this dataset before we discuss the idea."
- "Create a data analysis folder and summarize the data characteristics."
- "Tell me whether the data has enough signal for this direction."

## Job

This skill organizes pre-idea evidence gathering.
Its goal is not to approve or reject the idea.
Its goal is to produce a structured reference layer that helps the agent reason about data reality before ideation continues.

## Required Workspace

Create or maintain an English workspace named:

`data_analysis/`

Populate it with these Markdown files:

- `00_task_context.md`
- `01_data_overview.md`
- `02_data_characteristics.md`
- `03_quality_audit.md`
- `04_idea_fit_reference.md`
- `05_boundaries_and_uncertainty.md`
- `06_cross_dataset_generalization.md` (Optional, only if multiple datasets are provided)
- `final_reference_report.md`

## Analysis Order

1. restate the task and intended research direction
2. identify the data object and sample unit
3. profile structure, size, and modality coverage
4. inspect sparsity, imbalance, missingness, and signal density
5. inspect quality risks and structural defects
6. **Information Bounding**: establish the theoretical ceiling (SNR, intrinsic dimensionality) of the data
7. **Cross-Dataset Shift** (if applicable): analyze covariate shift, concept drift, and causal invariance across dataset clusters
8. summarize how the data may support or constrain the idea
9. state uncertainty and apply the Sufficiency Stopping Rule (see `ouroboros-boundary-guard.md` → Stopping Criterion; record `stopping_rule.satisfied` in `05_boundaries_and_uncertainty.md`)

## Dynamic Depth Rule (Meta-Attribute Driven)

The depth of analysis must follow the data's meta-attributes, not hard-coded domain templates. Concretely:

1. **Judge meta-attributes first** using the judgment signatures in `contracts/meta-attribute-contract.md §2.7`. Populate `meta.{structurality, continuity, spatio_temporal, density, info_bound}` with values from the defined value domains; never guess — mark `unknown` with a stated prerequisite if a judgment function cannot be run.
2. **Derive profiling depth** from the meta-attribute profile using the mapping table in `contracts/meta-attribute-contract.md §2.8`. Mark each analysis `M` (mandatory), `R` (recommended), or `—` (skipped with one-line reason).
3. **Probe deep characteristics** only for the `M`/`R` entries; do not run `—` analyses.

Examples:

- If the data is *Continuous and Sequential* (e.g., sensor waves, time-series), focus on signal-to-noise ratio, sensor drift, and event sparsity.
- If the data is *Discrete and Spatio-temporal* (e.g., categorical event logs with coordinates), focus on spatial clustering, temporal gaps, and category imbalance across regions.
- If the data is *Unstructured and Dense* (e.g., images or dense audio), focus on the clarity of the core features vs. background noise.

## Idea Boundary

Never turn this analysis into an idea verdict.

Allowed:

- "This dataset presents high sparsity risk for the proposed direction."
- "The current label coverage may limit ceiling performance."
- "The idea appears data-constrained under the present evidence."

Not allowed:

- "This idea is bad."
- "This idea should not be pursued."
- "The idea is invalid because the dataset ceiling appears low."

## Output Shape

Your final output should summarize:

- what the dataset appears to support
- what risks or bottlenecks are visible
- which findings are confirmed versus uncertain
- what remains unknown

The final tone must be advisory, not judicial.
