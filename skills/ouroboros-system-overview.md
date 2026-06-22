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
- data quality judgment
- safe cleaning
- structure normalization
- format conversion
- pre-idea dataset screening

## Core Rule

Do not evaluate a research idea before checking the dataset that is expected to support it.

## Covered Domains

- image detection and segmentation
- VQA and multimodal data
- text datasets
- numeric and tabular data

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

## Available Skills

- `ouroboros-orchestrator`
- `ouroboros-data-profiler`
- `ouroboros-quality-auditor`
- `ouroboros-cleaning-planner`
- `ouroboros-format-normalizer`
- `ouroboros-conversion-architect`
- `ouroboros-boundary-guard`
