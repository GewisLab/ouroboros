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

## Severity Levels

Prefer these labels:

- hard error
- likely error
- risk signal
- noteworthy but not confirmed wrong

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
