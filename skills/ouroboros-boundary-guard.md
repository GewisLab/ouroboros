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
- inherent noise/high variance

as automatic defects. For example, stock market data has high variance inherently; the IP102 dataset has an extreme long tail inherently. These are *characteristics*, not *errors*.

Do not convert:

- low ceiling expectations
- sector-specific benchmark limits
- sparse but real data characteristics

into blanket claims that the idea itself is bad or invalid.

## The Principle of Sufficiency (Stopping Rule)

To prevent infinite analysis loops, you must apply **Information Bounding**:
Stop analyzing when the information bounds are established. Once you have enough statistical evidence to prove whether the data's meta-attributes (and cross-dataset homology, if applicable) can support the idea's core hypothesis, **stop**. Do not endlessly mine trivial variances or deep correlations that do not alter the conclusion.

## Non-Interference with Native Reasoning

This skill is designed to *accelerate* your understanding of data, not to *control* or *handicap* your native reasoning.
If you observe a pattern that does not fit standard templates but is clearly supported by the data's meta-attributes, trust your native reasoning over rigid checklists.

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
