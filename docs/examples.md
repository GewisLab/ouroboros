# Examples

## Example 1: Detection Dataset Before Idea

User intent:
"I want to build a detector for a rare defect class."

Preferred sequence:

1. `ouroboros-orchestrator`
2. `ouroboros-pre-idea-analysis`
3. `ouroboros-data-profiler` (judge meta-attributes via contract §2.7 → derive depth via §2.8)
4. `ouroboros-quality-auditor`
5. `ouroboros-boundary-guard` (apply Stopping Criterion)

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
3. `ouroboros-data-profiler` (meta-attribute judgment + depth mapping — mandatory here, since the VQA→instruction structure is a continuity/structurality question)
4. `ouroboros-quality-auditor` (check linkage integrity between image/question/answer triples)
5. `ouroboros-format-normalizer`
6. `ouroboros-conversion-architect`
7. `ouroboros-boundary-guard`

Why:

- image-question-answer linkage may be incomplete
- the conversational structure may not yet be canonical
- conversion should follow structural clarification
- meta-attribute profile must precede any conversion judgment

## Example 3: Cleaning Before Conversion

User intent:
"Please clean this dataset and convert it into YOLO."

Preferred sequence:

1. `ouroboros-orchestrator`
2. `ouroboros-pre-idea-analysis`
3. `ouroboros-data-profiler` (meta-attribute judgment + depth mapping)
4. `ouroboros-quality-auditor`
5. `ouroboros-cleaning-planner`
6. `ouroboros-format-normalizer`
7. `ouroboros-conversion-architect`
8. `ouroboros-boundary-guard`

Why:

- cleaning should not silently remove important data
- messy coordinate semantics should be normalized before conversion
- YOLO compatibility depends on explicit target checks
- profiler must establish the meta-attribute profile before any lossy action

## Example 4: Numeric Dataset For Research Screening

User intent:
"Is this table enough to support the forecasting idea?"

Preferred sequence:

1. `ouroboros-orchestrator`
2. `ouroboros-pre-idea-analysis`
3. `ouroboros-data-profiler` (meta-attribute judgment + depth mapping — temporal/continuous axes are mandatory here)
4. `ouroboros-quality-auditor`
5. `ouroboros-boundary-guard` (apply Stopping Criterion)

Why:

- missingness, drift, and sample size may invalidate the idea
- the idea should be screened against data reality first
- the final output should remain a reference report, not a direct rejection of the idea

## Example 5: Cross-Dataset Generalization Screening

User intent:
"We have sensor data from 2020 and 2024. Will a model trained on one generalize to the other?"

Preferred sequence:

1. `ouroboros-orchestrator`
2. `ouroboros-pre-idea-analysis` (trigger §2.6 homology analysis — ≥2 datasets supplied)
3. `ouroboros-data-profiler` (per-cluster meta-attribute profiles)
4. cross-dataset homology pass → `06_cross_dataset_generalization.md` (covariate shift / concept drift / causal invariance per contract §2.6)
5. `ouroboros-boundary-guard` (Stopping Criterion)

Why:

- temporal shift may break the idea's generalization claim
- only homology tier `homogeneous` / `conditionally homogeneous` supports the claim
- the report stays advisory — it states the homology tier and invariant set, not a verdict on the idea
