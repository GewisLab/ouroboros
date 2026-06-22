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

- confuse rarity with corruption
- assume outliers are invalid
- prescribe destructive cleaning unless asked

## Output Shape

- audit scope
- expected structure
- findings
- severity and confidence
- evidence
- uncertainty
- recommended next skill
