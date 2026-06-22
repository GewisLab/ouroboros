---
name: ouroboros-data-profiler
type: reference-skill
role: profiling
---

# Ouroboros Data Profiler

## Use When

Use this skill when the goal is to understand the dataset before acting on it.

## Job

Profile:

- sample unit
- dataset size
- fields and schema
- missingness
- sparsity
- imbalance
- long-tail patterns
- basic distribution shape

When used inside pre-idea analysis, this skill should help populate:

- `01_data_overview.md`
- `02_data_characteristics.md`

## Questions To Answer

- what does one sample represent
- how much data is available
- which fields are present
- which fields are sparse or missing
- how labels or targets are distributed
- whether the data looks sufficient for the intended idea

## Dynamic Depth

The profiling depth should follow the data type and the research direction.

Examples:

- CV data may need annotation density, class balance, and resolution distribution
- VQA data may need modality alignment and answer diversity
- text data may need repetition, length distribution, and label granularity
- tabular data may need missingness concentration, leakage risk, and zero inflation

## Do Not

- call sparsity an error by default
- call imbalance a defect by default
- recommend deletion as the first move

## Output Shape

- data object
- sample unit
- visible schema
- scale summary
- distribution findings
- sparsity and missingness findings
- open questions
- recommended next skill
