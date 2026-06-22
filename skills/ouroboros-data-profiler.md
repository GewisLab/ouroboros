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

## Questions To Answer

- what does one sample represent
- how much data is available
- which fields are present
- which fields are sparse or missing
- how labels or targets are distributed
- whether the data looks sufficient for the intended idea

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
