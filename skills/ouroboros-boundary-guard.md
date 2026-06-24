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

To prevent infinite analysis loops, you must apply **Information Bounding** with an explicit, computable stopping criterion. Stop analyzing when the information bounds are established. Do not endlessly mine trivial variances or deep correlations that do not alter the conclusion.

### Stopping Criterion (Operational Definition)

Analysis stops when **all three** of the following hold:

1. **Bound Established**: Every meta-attribute dimension in `contracts/meta-attribute-contract.md §2.7` that is marked `M` (mandatory) for this dataset's profile has a non-`unknown` value recorded, AND `meta.info_bound` (SNR, intrinsic dim) is either estimated or explicitly bounded by an aleatoric-noise argument.
2. **Conclusion Stable**: The `idea-fit` judgment (supportive / constraining / mixed / insufficient-evidence) in `04_idea_fit_reference.md` has not changed across the last two analysis iterations. Re-running any mandatory analysis would not flip the judgment.
3. **Marginal Return Negative**: A new measurement would only refine a known statistic within its confidence interval and cannot change the idea-fit judgment. Stated explicitly as: `next_probe → Δjudgment = none`.

When all three hold, write a single line at the bottom of `05_boundaries_and_uncertainty.md`:

```
stopping_rule.satisfied = true
reason = <one of: bound_established | conclusion_stable | marginal_return_negative>
residual_uncertainty = <list>
```

### Anti-Stop Failures (must NOT trigger stop)

- Missing a mandatory meta-attribute value (`unknown`) ⇒ keep analyzing or explicitly mark `prerequisite_missing`.
- Open `hard error` / `likely error` findings in `03_quality_audit.md` ⇒ do not stop until resolved or explicitly bounded.
- `idea-fit` judgment is `insufficient-evidence` AND a feasible probe exists ⇒ do not stop; execute the probe.

### Non-Interference with Native Reasoning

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
