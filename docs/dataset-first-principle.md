# Dataset-First Principle

## Core Claim

An idea should not be evaluated in isolation from the dataset that is expected to support it.

## Why This Matters

Many apparently strong research ideas fail for reasons that are visible before any training starts:

- not enough data
- too much sparsity
- severe class imbalance
- weak labels
- mismatched schema
- missing modalities
- noisy or contradictory annotations

## What An Agent Should Check First

Before discussing idea quality, an agent should ask:

- what is the sample unit
- how much data exists
- which fields or modalities are actually present
- whether the labels are usable
- whether distribution problems are likely to affect the objective
- whether the structure is stable enough for preprocessing and conversion

## Principle In Practice

Idea-first thinking says:
"The task is interesting, so the project looks promising."

Dataset-first thinking says:
"The task may be interesting, but the dataset must be judged before we trust the project direction."

That judgment should be recorded as a reference layer, not as a final ruling on the idea.

## Expected Agent Behavior

An agent using Ouroboros should:

- inspect data before endorsing an idea
- report uncertainty early
- distinguish anomaly from defect
- avoid claiming feasibility without evidence
- warn when the data appears insufficient for the proposed direction
- avoid converting data constraints into a categorical rejection of the idea
