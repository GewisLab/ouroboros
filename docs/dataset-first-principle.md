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

Before discussing idea quality, an agent should evaluate the data's meta-attributes via the judgment signatures in `contracts/meta-attribute-contract.md §2.7` (Structurality, Continuity, Spatio-temporal, Density, Information Bounding, Distributional Homology) and ask:

- what is the sample unit and core signal
- how much data exists
- what are the sparsity and distribution characteristics of the core signal (each finding with `raw_stat` + `method` + `confidence`)
- whether the meta-attributes align with the requirements of the objective
- whether the structure is stable enough for preprocessing and conversion
- whether the information bound (SNR / intrinsic dimensionality) places a ceiling on the idea
- whether cross-dataset homology (if §2.6 trigger fires) supports a generalization claim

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
