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

## Dynamic Depth (Meta-Attribute Driven)

Do not use fixed templates for specific domains (like CV or NLP). Instead, determine the profiling depth by extracting the data's meta-attributes (see `contracts/meta-attribute-contract.md`):

1. **Structurality**: Is it strong (tables), semi (JSON), or unstructured (raw text/signals)?
2. **Continuity**: Are the core signals discrete (categories, tokens) or continuous (sensor waves, pixels)?
3. **Spatio-temporal**: Is the data static, sequential, spatial, or spatio-temporal?
4. **Density/Sparsity**: Is the core signal dense or sparse?

Based on these attributes, dynamically profile:
- The distribution of the core signal (e.g., continuous waveform variance, discrete token frequency).
- The nature of the sparsity (e.g., rare events in a sequence, empty fields in a structure).
- The potential sources of noise relevant to those attributes.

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
