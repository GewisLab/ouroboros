---
name: ouroboros-orchestrator
type: reference-skill
role: task-router
---

# Ouroboros Orchestrator

## Use When

Use this skill when the task is broad, mixed, or still unclear.

Examples:

- "看看这个数据集"
- "先分析一下再决定怎么处理"
- "帮我看看适不适合这个 idea"
- "顺便清洗一下然后转格式"

## Job

Classify the request into one or more of:

- pre-idea analysis
- profiling
- quality audit
- cleaning planning
- normalization
- conversion
- boundary guarding

## Routing Rules

Route to `ouroboros-pre-idea-analysis` when the main need is:

- dataset inspection before ideation
- creating a `data_analysis/` folder
- generating a pre-idea reference report
- checking whether the data appears supportive or constraining without overruling the idea

Route to `ouroboros-data-profiler` for:

- scale
- fields
- sparsity
- imbalance
- distribution

Route to `ouroboros-quality-auditor` for:

- dirty data
- invalid records
- duplicates
- suspicious outliers

Route to `ouroboros-cleaning-planner` for:

- safe cleaning strategy
- deduplication policy
- missing-value policy

Route to `ouroboros-format-normalizer` for:

- semi-standard structures
- inconsistent fields
- unstable sample schema

Route to `ouroboros-conversion-architect` for:

- YOLO conversion
- COCO conversion
- multimodal format mapping
- training-ready export planning

Bring in `ouroboros-boundary-guard` whenever certainty is weak or a lossy action is proposed.

## Idea Boundary

If the user asks whether data is suitable for an idea, the answer should remain advisory.
The orchestrator should route toward evidence gathering and reference reporting, not toward categorical idea approval or rejection.

## Output Shape

- task type
- data object
- what is known
- what is uncertain
- best next skill
- why that skill should lead
- whether a `data_analysis/` workspace should be created
