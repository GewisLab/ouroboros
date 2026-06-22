# Ouroboros

<p align="center">
  <img src="logo.png" alt="Ouroboros Logo" width="600"/>
</p>

[简体中文](README_zh.md) | [English](README.md)

## What It Is

Ouroboros is no longer a CLI-first codebase.
It is a skill-first reference repository for agentic data understanding, data preprocessing, data quality judgment, data normalization, and dataset format conversion.

This repository is designed to help an AI agent remember the correct order of reasoning before a research idea is evaluated:

1. inspect the dataset first
2. estimate whether the data is sufficient
3. identify sparsity, imbalance, noise, and hidden risks
4. decide whether cleaning or normalization is needed
5. convert formats only after structural constraints are clear

The goal is simple:
good ideas should not be judged before the data is understood.

## Why This Exists

In an automated research pipeline, starting with ideas before inspecting data often leads to false optimism.
Some datasets look promising but are too sparse, too small, too noisy, too imbalanced, or structurally mismatched for the intended task.

Ouroboros exists to make dataset-first judgment a stable behavior for agents.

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

## Repository Structure

```text
ouroboros/
├── skills/
│   ├── ouroboros-system-overview.md
│   ├── ouroboros-orchestrator.md
│   ├── ouroboros-data-profiler.md
│   ├── ouroboros-quality-auditor.md
│   ├── ouroboros-cleaning-planner.md
│   ├── ouroboros-format-normalizer.md
│   ├── ouroboros-conversion-architect.md
│   └── ouroboros-boundary-guard.md
├── docs/
│   ├── skill-suite-design.md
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

## Skills

- `ouroboros-system-overview`: short global memory for the entire repository
- `ouroboros-orchestrator`: routes broad requests to the right specialist skill
- `ouroboros-data-profiler`: inspects scale, fields, sparsity, and distributions
- `ouroboros-quality-auditor`: finds invalid records, drift, inconsistency, and quality risk
- `ouroboros-cleaning-planner`: designs cleaning strategies with explicit loss awareness
- `ouroboros-format-normalizer`: turns messy or semi-standard structures into canonical ones
- `ouroboros-conversion-architect`: plans and validates conversions into target formats
- `ouroboros-boundary-guard`: prevents overclaiming, hidden loss, and unsafe assumptions

## How To Use This Repository

Use this repository as a reference skill pack inside another agent or automated research system.
It is not tied to Trae, and it is not presented as an installable CLI or Python package.

The intended pattern is:

1. load the repository or selected skill documents into your agent context
2. let the agent classify the task
3. let the agent inspect the dataset before evaluating the idea
4. let the agent route to profiling, auditing, cleaning, normalization, or conversion guidance

## License

MIT License. See [LICENSE](LICENSE).
