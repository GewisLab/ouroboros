# Ouroboros Routing Guide

## Goal

This guide tells an agent which skill should lead for a given class of task.

## Routing Rule

If the request is broad, mixed, or ambiguous, start with `ouroboros-orchestrator`.

## Skill Selection

Use `ouroboros-pre-idea-analysis` when the user wants to:

- analyze the dataset before ideation
- create a `data_analysis/` folder
- produce a final English Markdown reference report
- understand whether the dataset appears supportive or constraining for an idea

Use `ouroboros-data-profiler` when the user wants to:

- determine the data's meta-attributes via the judgment signatures in `contracts/meta-attribute-contract.md §2.7`
- derive profiling depth from the mapping table in `contracts/meta-attribute-contract.md §2.8`
- inspect the core signal and its distribution (with `raw_stat` + `method` + `confidence`)
- understand missingness or sparsity
- inspect long-tail or noise patterns based on meta-attributes

Use `ouroboros-quality-auditor` when the user wants to:

- find dirty data
- detect invalid records
- inspect annotation quality
- identify duplicates or suspicious outliers

Use `ouroboros-cleaning-planner` when the user wants to:

- clean a dataset
- repair inconsistencies
- deduplicate safely
- define a missing-value policy

Use `ouroboros-format-normalizer` when the user wants to:

- reconcile semi-standard data
- align inconsistent fields
- stabilize structure before conversion

Use `ouroboros-conversion-architect` when the user wants to:

- convert into YOLO
- convert into COCO
- convert into a training-ready target structure
- map a non-standard structure into a standard format

Use `ouroboros-boundary-guard` when:

- semantics are ambiguous
- evidence is weak
- a destructive action is proposed
- a conversion may be lossy

## Sequence Preference

The preferred order is:

1. orchestrate
2. create `data_analysis/` if pre-idea analysis is required
3. profile (judge meta-attributes via §2.7 → derive depth via §2.8)
4. audit if needed (findings must carry `severity` + `confidence` + `raw_stat` + `evidence` + `severity_reason`)
5. plan cleaning if needed
6. normalize if needed
7. convert if justified
8. guard boundaries throughout (apply the Stopping Criterion before closing the workspace)

## Anti-Pattern

Do not jump from a vague user request directly to format conversion.
Do not decide that data is ready for research use before inspecting scale, structure, and quality.
Do not let dataset analysis replace scientific judgment about the idea.
Do not close `data_analysis/` while `stopping_rule.satisfied = false` and a missing prerequisite is undocumented.
