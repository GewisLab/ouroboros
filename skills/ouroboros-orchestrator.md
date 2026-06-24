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
- meta-attribute judgment (see `contracts/meta-attribute-contract.md §2.7`)

Route to `ouroboros-quality-auditor` for:

- dirty data
- invalid records
- duplicates
- suspicious outliers
- contradictions / protocol violations (not statistical characteristics — those belong to the profiler)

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

## Multi-Skill Conflict Resolution

When a request matches multiple skills, apply this priority (highest first):

1. `ouroboros-boundary-guard` — always wins if a destructive/lossy action is proposed or evidence is weak.
2. `ouroboros-pre-idea-analysis` — wins if the request is idea-adjacent (mentions idea/feasibility/suitability/screening); it then sub-commissions the others as needed.
3. `ouroboros-quality-auditor` — wins over profiler/cleaning when the user explicitly asks about errors/dirt/defects/trust.
4. `ouroboros-cleaning-planner` → `ouroboros-format-normalizer` → `ouroboros-conversion-architect` — execute in this fixed order when a chain is requested; never skip ahead.
5. `ouroboros-data-profiler` — default fallback when no higher-priority signal exists.

Never run two specialist skills in parallel on the same output file; serialize them and pass the prior skill's artifact as input.

## Skill Exit Conditions

A skill is "done" and may hand off only when:
- its declared `Output Shape` fields are all populated, AND
- `recommended next skill` is set (or explicitly `none`), AND
- any open `unknown` meta-attribute field is either resolved or explicitly bounded with a stated prerequisite.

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
