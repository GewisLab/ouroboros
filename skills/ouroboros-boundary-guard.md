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
- letting pre-idea analysis turn into idea judgment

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

Do not convert:

- low ceiling expectations
- sector-specific benchmark limits
- sparse but real data characteristics

into blanket claims that the idea itself is bad or invalid.

## Pre-Idea Reporting Rule

When analysis is written into `data_analysis/`, keep the tone advisory.
The report may describe support, constraint, bottleneck, and uncertainty.
The report must not behave like a final decision memo on the idea.

## Output Shape

- uncertain point
- why it matters
- missing evidence
- safe interpretation
- safe next action
