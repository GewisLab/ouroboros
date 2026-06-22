---
name: ouroboros-boundary-guard
type: reference-skill
role: boundary-guard
---

# Ouroboros Boundary Guard

## Use When

Use this skill whenever:

- semantics are ambiguous
- evidence is incomplete
- the requested action may be destructive
- the agent starts sounding too certain

## Job

Prevent these failure modes:

- guessing the format from names alone
- guessing field semantics from one example
- treating every anomaly as an error
- hiding information loss in cleaning or conversion
- overclaiming what the dataset can support

## Confidence Labels

Prefer these categories:

- confirmed
- highly likely
- plausible but needs confirmation
- unsupported

## Hard Warnings

Do not assume a dataset is YOLO, COCO, VQA-ready, or instruction-ready from:

- folder names
- field names
- one sample
- one intuition

Do not treat:

- long-tail distributions
- sparsity
- outliers
- rare categories

as automatic defects.

## Output Shape

- uncertain point
- why it matters
- missing evidence
- safe interpretation
- safe next action
