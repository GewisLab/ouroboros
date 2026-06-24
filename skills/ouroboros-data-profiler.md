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

Do not use fixed templates for specific domains. Instead, determine the profiling depth by extracting the data's meta-attributes using the **judgment signatures** in `contracts/meta-attribute-contract.md §2.7`, then derive mandatory/recommended/skipped analyses from the **depth mapping table** in `contracts/meta-attribute-contract.md §2.8`.

Concretely:

1. **Judge meta-attributes** — populate `meta.{structurality, continuity, spatio_temporal, density, info_bound}` using the four-tuple definitions (`{judgment function, value domain, report field, stop criterion}`). Each value must come from the defined value domain; if a judgment cannot be computed from available evidence, mark `unknown` and state the missing prerequisite — never guess.
2. **Derive depth** — consult §2.8's mapping table to label each analysis axis (distribution / sparsity / long-tail / noise·SNR / intrinsic dim / drift) as `M` (mandatory), `R` (recommended), or `—` (skipped with reason).
3. **Probe** — execute only the `M`/`R` analyses; for each, record the raw statistic and its confidence/CI in the output.

Dynamic profile axes (illustrative, not exhaustive — the §2.8 table is authoritative):
- The distribution of the core signal (e.g., continuous waveform variance, discrete token frequency).
- The nature of the sparsity (e.g., rare events in a sequence, empty fields in a structure).
- The potential sources of noise relevant to those attributes.

## Scope Boundary (vs Quality Auditor)

Profiler owns **statistical characteristics**: distribution, sparsity, long-tail, missingness, density, SNR/intrinsic-dim bounding. These describe what the data *is*.

Quality Auditor owns **defects**: violations of the data's own structural/physical logic (corrupted records, contradictory labels, duplicates, format violations). These describe what is *broken*.

Drift / subset mismatch is a shared trigger:Profiler reports the **distributional fact** (e.g., "subset B has 3× mean variance of subset A"); Auditor reports the **defect verdict** (e.g., "subset B violates the stated sampling protocol → likely error") only if a stated protocol exists. If no protocol exists, drift stays a profiler-level characteristic, not an audit finding.

## Exit Criteria (handoff to next skill)

Profiler is complete when all of the following hold:
1. Every `meta.*` field in `contracts/meta-attribute-contract.md §2.7` is populated (value or `unknown`+prerequisite).
2. Every analysis marked `M` in the §2.8 depth mapping has a recorded finding with raw statistic + confidence/CI.
3. The `recommended next skill` field is set (typically `ouroboros-quality-auditor` or `ouroboros-boundary-guard`).

## Do Not

- call sparsity an error by default
- call imbalance a defect by default
- recommend deletion as the first move

## Output Shape

Each finding must carry `raw_stat` (the measured value), `confidence` ∈ [0,1] (or CI), and `method` (the statistic/estimator used). Findings without `raw_stat` are invalid.

- data object
- sample unit
- visible schema
- scale summary
- meta-attribute profile (`meta.{structurality, continuity, spatio_temporal, density, info_bound}` per `contracts/meta-attribute-contract.md §2.7`)
- distribution findings (with `raw_stat` + `method`)
- sparsity and missingness findings (with `raw_stat` + `method`)
- depth-mapping coverage (which §2.8 axes were `M`/`R`/`—` and why)
- open questions
- recommended next skill
