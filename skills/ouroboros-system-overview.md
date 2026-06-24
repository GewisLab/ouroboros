---
name: ouroboros-system-overview
type: reference-skill
role: global-memory
---

# Ouroboros System Overview

## Purpose

Use this document to quickly remember what Ouroboros is for.

Ouroboros is a dataset-first skill system for:

- data understanding
- pre-idea data analysis
- data quality judgment
- safe cleaning
- structure normalization
- format conversion
- pre-idea dataset screening

## Core Rule

Do not evaluate a research idea before checking the dataset that is expected to support it.
Do not let dataset analysis replace ideation.

## Covered Domains

Ouroboros is domain-agnostic by design. It does not enumerate supported domains; instead it analyzes any dataset through its meta-attributes (Structurality, Continuity, Spatio-temporal, Density, Information Bounding, Distributional Homology) as defined in `contracts/meta-attribute-contract.md`. See the README "Repository Focus" section for illustrative — not exhaustive — domain examples.

## Excluded Domains

- biology
- medicine
- life sciences

## Working Order

1. understand the data object
2. inspect scale and structure
3. inspect sparsity, imbalance, and quality
4. decide whether cleaning is needed
5. decide whether normalization is needed
6. convert only after source and target constraints are clear
7. write the outcome as a reference, not an idea verdict

## Standard Workspace

When pre-idea analysis is required, create or maintain:

`data_analysis/`

This workspace should contain English Markdown reports that describe evidence, risk, fit, and uncertainty.

## Available Skills

- `ouroboros-orchestrator`
- `ouroboros-pre-idea-analysis`
- `ouroboros-data-profiler`
- `ouroboros-quality-auditor`
- `ouroboros-cleaning-planner`
- `ouroboros-format-normalizer`
- `ouroboros-conversion-architect`
- `ouroboros-boundary-guard`
