# Ouroboros

<p align="center">
  <img src="logo.png" alt="Ouroboros Logo" width="600"/>
</p>

[简体中文](README_zh.md) | [English](README.md)

## What It Is

Ouroboros is a dataset intelligence repository for AI agents.
It helps agents analyze data before ideation, understand data characteristics, inspect quality and risk, plan cleaning and normalization, and design format conversion.

The core goal is simple:
understand the data before trusting the idea.

## What Ouroboros Can Do

- inspect dataset scale, schema, modality, and sample unit
- analyze sparsity, imbalance, long-tail structure, and signal density
- identify data quality risks, inconsistency, duplication, and suspicious defects
- distinguish real data characteristics from actual data problems
- organize pre-idea analysis into a standard `data_analysis/` workspace
- produce English Markdown analysis reports for downstream systems
- plan cleaning without hiding information loss
- normalize messy or semi-standard structures
- design conversions into target formats such as YOLO, COCO, multimodal structures, text formats, and numeric training-ready tables

## Why It Matters

In real research workflows, many ideas look strong until the data is inspected closely.
The dataset may be too small, too sparse, too imbalanced, too noisy, or structurally mismatched for the intended direction.

Ouroboros exists to make dataset-first reasoning a stable behavior for agents.

## Repository Focus

This repository focuses on general machine learning data preparation, including:

- image detection and segmentation datasets
- VQA and multimodal datasets
- text datasets
- numeric and tabular datasets
- generic training-ready data structures

This repository does **not** target biology, medicine, or life sciences.

## Core Principles

- evidence first
- schema before action
- data before idea
- anomaly is not automatically an error
- destructive cleaning must be explicit
- format conversion requires target-contract checks
- pre-idea analysis must not overrule ideation

## Typical Workflow

1. understand what kind of data is being analyzed
2. create or maintain the `data_analysis/` workspace when pre-idea analysis is needed
3. inspect dataset structure, size, and modality coverage
4. analyze characteristics such as sparsity, imbalance, missingness, and signal density
5. audit quality risks and structural issues
6. summarize what the data appears to support or constrain
7. clean, normalize, or convert only when justified by evidence

## Supported Data Directions

Ouroboros is designed for general machine learning data preparation, including:

- image detection and segmentation datasets
- VQA and multimodal datasets
- text datasets
- numeric and tabular datasets
- other general training-ready data structures

It does not target biology, medicine, or life sciences.

## Repository Structure

```text
ouroboros/
├── skills/
│   ├── ouroboros-system-overview.md
│   ├── ouroboros-pre-idea-analysis.md
│   ├── ouroboros-orchestrator.md
│   ├── ouroboros-data-profiler.md
│   ├── ouroboros-quality-auditor.md
│   ├── ouroboros-cleaning-planner.md
│   ├── ouroboros-format-normalizer.md
│   ├── ouroboros-conversion-architect.md
│   └── ouroboros-boundary-guard.md
├── docs/
│   ├── skill-suite-design.md
│   ├── analysis-workspace-contract.md
│   ├── idea-interference-boundary.md
│   ├── routing-guide.md
│   ├── dataset-first-principle.md
│   └── examples.md
├── contracts/
│   ├── cv-detection-segmentation.md
│   ├── vqa-multimodal.md
│   ├── text-datasets.md
│   └── numeric-tabular.md
├── logo.png
├── README.md
└── README_zh.md
```

## Main Capabilities

- `Pre-Idea Analysis`: builds evidence before idea evaluation
- `Data Profiling`: explains scale, fields, schema, distribution, and coverage
- `Quality Auditing`: finds defects, risks, inconsistencies, and suspicious cases
- `Cleaning Planning`: proposes safe cleaning actions with explicit reversibility
- `Format Normalization`: stabilizes messy structures before downstream use
- `Conversion Planning`: prepares mappings into target dataset formats
- `Boundary Guarding`: prevents overclaiming and keeps analysis advisory

## Output

For pre-idea analysis, Ouroboros uses an English Markdown workspace named:

`data_analysis/`

The standard output includes:

- task context
- data overview
- data characteristics
- quality audit
- idea-fit reference
- boundaries and uncertainty
- final reference report

## How To Use This Repository

Use this repository as a reference layer inside your agent or automated research system.

Recommended usage:

1. load the repository or selected documents into the agent context
2. classify the task as profiling, audit, cleaning, normalization, conversion, or pre-idea analysis
3. create `data_analysis/` when the task is idea-adjacent dataset analysis
4. generate English Markdown reports as the stable output layer
5. use those reports as evidence for later research decisions

The repository structure under `skills/`, `docs/`, and `contracts/` defines how the agent should reason, what boundaries it should respect, and how analysis outputs should be organized.

## License

MIT License. See [LICENSE](LICENSE).
