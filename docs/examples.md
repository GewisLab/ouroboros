# Examples

## Example 1: Detection Dataset Before Idea

User intent:
"I want to build a detector for a rare defect class."

Preferred sequence:

1. `ouroboros-orchestrator`
2. `ouroboros-pre-idea-analysis`
3. `ouroboros-data-profiler`
4. `ouroboros-quality-auditor`
5. `ouroboros-boundary-guard`

Why:

- the rare class may be too sparse
- class imbalance may dominate the outcome
- the research idea should not be judged before the label distribution is known
- the conclusion should be written as a `data_analysis/` reference rather than an idea verdict

## Example 2: Multimodal Dataset Readiness

User intent:
"Can this VQA dataset support instruction tuning?"

Preferred sequence:

1. `ouroboros-orchestrator`
2. `ouroboros-pre-idea-analysis`
3. `ouroboros-data-profiler`
4. `ouroboros-format-normalizer`
5. `ouroboros-conversion-architect`

Why:

- image-question-answer linkage may be incomplete
- the conversational structure may not yet be canonical
- conversion should follow structural clarification

## Example 3: Cleaning Before Conversion

User intent:
"Please clean this dataset and convert it into YOLO."

Preferred sequence:

1. `ouroboros-orchestrator`
2. `ouroboros-pre-idea-analysis`
3. `ouroboros-quality-auditor`
4. `ouroboros-cleaning-planner`
5. `ouroboros-format-normalizer`
6. `ouroboros-conversion-architect`
7. `ouroboros-boundary-guard`

Why:

- cleaning should not silently remove important data
- messy coordinate semantics should be normalized before conversion
- YOLO compatibility depends on explicit target checks

## Example 4: Numeric Dataset For Research Screening

User intent:
"Is this table enough to support the forecasting idea?"

Preferred sequence:

1. `ouroboros-orchestrator`
2. `ouroboros-pre-idea-analysis`
3. `ouroboros-data-profiler`
4. `ouroboros-quality-auditor`
5. `ouroboros-boundary-guard`

Why:

- missingness, drift, and sample size may invalidate the idea
- the idea should be screened against data reality first
- the final output should remain a reference report, not a direct rejection of the idea
