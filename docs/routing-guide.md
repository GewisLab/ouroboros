# Ouroboros Routing Guide

## Goal

This guide tells an agent which skill should lead for a given class of task.

## Routing Rule

If the request is broad, mixed, or ambiguous, start with `ouroboros-orchestrator`.

## Skill Selection

Use `ouroboros-data-profiler` when the user wants to:

- inspect fields
- inspect dataset size
- understand missingness or sparsity
- inspect distribution, long-tail, or imbalance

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
2. profile
3. audit if needed
4. plan cleaning if needed
5. normalize if needed
6. convert if justified
7. guard boundaries throughout

## Anti-Pattern

Do not jump from a vague user request directly to format conversion.
Do not decide that data is ready for research use before inspecting scale, structure, and quality.
