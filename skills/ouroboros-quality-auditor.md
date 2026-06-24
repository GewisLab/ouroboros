---
name: ouroboros-quality-auditor
type: reference-skill
role: quality-audit
---

# Ouroboros Quality Auditor

## Use When

Use this skill when the goal is to inspect whether the dataset is trustworthy.

## Job

Audit for:

- invalid records
- structural inconsistency
- duplicate or near-duplicate samples
- contradictory annotations
- suspicious outliers
- drift or subset mismatch

## Scope Boundary (vs Data Profiler)

Auditor owns **defects**: violations of the data's own structural or physical logic (corrupted records, negative width, timestamps from the future, contradictory annotations, exact/near-duplicates, file header corruption).

Profiler owns **statistical characteristics** (distribution, sparsity, long-tail, variance, drift-as-fact). Do not re-report profiler findings as audit items.

Drift → defect escalation rule: Auditor may declare drift a defect *only if* a stated sampling/protocol constraint exists and is violated. Otherwise drift remains a profiler characteristic. Inherent aleatoric variance (financial noise, IP102 long tail) is never an audit finding.

## Severity Levels

Prefer these labels, each paired with a confidence value in `[0,1]` and the raw evidence statistic:

| Label | Confidence required | Must include |
|---|---|---|
| hard error | ≥0.9 | raw offending record(s) + violated constraint |
| likely error | 0.7–0.9 | raw statistic + reasoning |
| risk signal | 0.5–0.7 | supporting statistic |
| noteworthy but not confirmed wrong | <0.5 | observation + what would confirm |

Every finding must carry: `severity`, `confidence`, `raw_stat` (the measured value), `evidence` (records / counts / linkage), `severity_reason` (why this label, not the next). Findings without `raw_stat` are invalid.

## Do Not

- confuse natural sparsity or long-tail rarity with corruption
- confuse inherent domain variance (aleatoric uncertainty) with system errors (e.g., massive price swings in finance are natural, not bugs)
- assume outliers are invalid (unless they violate physical/logical constraints, like a negative weight)
- prescribe destructive cleaning unless asked

## Meta-Attribute Check

When auditing, refer back to the data's meta-attributes (e.g., is it Continuous/Sequential?). An error in sequential data might be a dropped frame; an error in structured discrete data might be a missing foreign key. Frame your audit findings within the correct attribute context.

## Output Shape

- audit scope
- expected structure
- findings
- severity and confidence
- evidence
- uncertainty
- recommended next skill
