# Meta-Attribute Data Contract

This contract defines the core cognitive framework for analyzing datasets in Ouroboros. It replaces rigid domain-specific templates (like CV, NLP, Tabular) with a dynamic, meta-attribute-based approach.

## 1. The Core Principle: Discard Domain Assumptions

Do not start by asking "Is this a Computer Vision or an NLP dataset?". 
Start by asking: "What are the structural, continuous, spatio-temporal, and density properties of this data?"

By analyzing data through its meta-attributes, you can accurately profile *any* dataset—whether it's autonomous driving point clouds, atmospheric pollution sensor readings, LLM instruction pairs, or standard CV bounding boxes.

## 2. Meta-Attribute Dimensions

When evaluating any dataset, assess it across these advanced cognitive dimensions:

### 2.1 Structurality (How is the data organized?)
*   **Strongly Structured:** Strict schemas, tabular formats, relational databases (e.g., SQL, CSV).
*   **Semi-Structured:** Hierarchical, flexible schemas with nested fields (e.g., JSON, XML).
*   **Unstructured:** Raw signal streams without explicit internal schemas (e.g., raw text, raw image pixels, audio waves).

### 2.2 Continuity (What is the nature of the core signal?)
*   **Discrete:** Categorical labels, text tokens, unique identifiers.
*   **Continuous:** Sensor readings, pixel intensities, bounding box coordinates, electromagnetic waveforms.

### 2.3 Spatio-temporal Properties (Does it map to physical reality?)
*   **Static:** Independent samples with no temporal or spatial relation to others (e.g., standard classification images, independent sentences).
*   **Sequential/Temporal:** Time-series data, ordered text, sensor logs.
*   **Spatial:** Geolocation data, point clouds, astronomical mappings.
*   **Spatio-temporal:** Video sequences, moving object trajectories, atmospheric weather patterns over time.

### 2.4 Density & Sparsity (How concentrated is the signal?)
*   **Dense:** Information is present uniformly across the sample (e.g., an image where every pixel matters, a fully populated table).
*   **Sparse:** The core signal occupies only a small fraction of the available space/dimensions (e.g., bounding boxes on a large background, rare event logs, highly zero-inflated matrices).

### 2.5 Information Capacity & Bounding (Where is the ceiling?)
*   **Intrinsic Dimensionality:** What is the true "degree of freedom" of the signal? (e.g., high-res images might only contain low-dimensional semantic variance).
*   **Signal-to-Noise Ratio (SNR) Bound:** What is the inherent, irreducible noise (aleatoric uncertainty) in this distribution? (e.g., US stock market data inherently contains massive irreducible noise; this is a *feature*, not a *defect*).

### 2.6 Distributional Homology (For Multiple Datasets / Data Clusters)

**Trigger Criterion (must satisfy ≥1 to activate §2.6 + 06 file):**
- ≥2 datasets explicitly supplied, OR
- ≥1 dataset internally partitionable along a documented axis: time (e.g., 2020 vs 2024 splits), source/collector, geography, sensor revision, label-policy change, OR
- user states a cross-dataset / cross-domain / temporal generalization claim.

If none hold, §2.6 is skipped and `06_cross_dataset_generalization.md` is NOT created.

**Detection Methods (per dataset pair, mandatory):**
- **Covariate Shift:** distributional divergence on input features. For continuous: KS / Wasserstein / ψ-divergence with bootstrap CI. For discrete: χ² or PSI (Population Stability Index). Report `ψ_or_KS` and `significant_shift flag` at α=0.05.
- **Concept Drift:** joint shift of `P(Y|X)`. Fit a simple calibrated reference model on cluster A, evaluate on cluster B; drift declared if performance drop exceeds a pre-stated threshold Δ or if calibration ECE degrades beyond tolerance. Report `Δ_perf`, `Δ_ece`, `drift_flag`.
- **Causal Invariance:** stable features across clusters. Identify feature subset whose conditional relationship with the target holds in all clusters (anchor features). Report `invariant_feature_set` and the falsification test used.

**Evaluation Vocabulary (homology tier):**
- `homogeneous` — no significant covariate/concept shift; invariant set covers core signal
- `conditionally homogeneous` — shift present but anchor features identified; generalization viable with conditioning
- `heterogeneous` — concept drift confirmed or no invariant set found; generalization claim unsupported

**Report fields (for `06_cross_dataset_generalization.md`):**
`homology.tier`, `homology.pairs[].{pair_id, covariate_shift, concept_drift, invariant_set, confidence}`

### 2.7 Meta-Attribute Judgment Signatures (Operational Layer)

The six dimensions above are vocabulary; this section turns them into executable judgment functions. Each dimension is defined as a four-tuple: `{判定函数, 取值域, 报告字段, 停止判据}`. An agent must populate the report field with a value drawn from the value domain, produced by applying the judgment function to the data. When a function cannot be computed from available evidence, the agent must mark the field `unknown` and state the missing prerequisite — never guess.

| Dimension | Judgment Function (inputs → output) | Value Domain | Report Field |
|---|---|---|---|
| Structurality | `f(schema_artifacts) → level` reads file headers / table DDL / JSON keys; returns the strictest schema that holds across ≥95% of samples | `strong` \| `semi` \| `unstructured` | `meta.structurality` |
| Continuity | `f(core_signal_type) → nature` inspects whether the primary signal is enumerable (categories/tokens) or real-valued (sensors/pixels/coords) | `discrete` \| `continuous` \| `mixed` | `meta.continuity` |
| Spatio-temporal | `f(index_keys) → type` checks for timestamp/coord/sequence index presence and whether pairs are order-dependent | `static` \| `temporal` \| `spatial` \| `spatio-temporal` | `meta.spatio_temporal` |
| Density/Sparsity | `f(signal_support_ratio) → level` = (non-trivial-signal volume) / (total sample volume); thresholds: `>0.5 dense`, `0.1-0.5 moderate`, `<0.1 sparse` | `dense` \| `moderate` \| `sparse` | `meta.density` |
| Information Bounding | `f(SNR_estimate, intrinsic_dim_estimate)` produces `(snr_db, id_ratio)`; id_ratio = intrinsic_dim / ambient dim | `snr_db ∈ ℝ≥0`, `id_ratio ∈ (0,1]` | `meta.info_bound` |
| Distributional Homology | `f(cluster_pairwise_metrics)` returns per-pair `(KS_or_ψ_divergence, concept_drift_flag, invariant_feature_set)` | per-pair triple | `meta.homology` (multi-dataset only) |

When a metric is bounded by irreducible aleatoric noise (e.g., financial variance, IP102 long tail), the agent must record it under `meta.info_bound` as a *characteristic*, not under the quality audit as a defect.

### 2.8 Dynamic Depth Mapping (Meta-Attribute → Profiling Depth)

Profiling depth is a function of the meta-attribute assignment, not a fixed checklist. Apply this mapping to decide which analyses are mandatory (`M`), recommended (`R`), or skipped (`—`):

| Meta-attribute profile | Distribution | Sparsity | Long-tail | Noise/SNR | Intrinsic dim | Drift |
|---|---|---|---|---|---|---|
| Continuous + Sequential | R | M | — | M | R | M |
| Continuous + Spatial/Spatio-temporal | M | M | — | M | R | R |
| Discrete + Static + Dense | M | R | M | R | — | — |
| Discrete + Sparse (rare events) | M | M | M | — | R | R |
| Unstructured + Dense (image/audio) | R | R | M | M | M | — |

`M` analyses must appear in `02_data_characteristics.md`. `R` analyses appear only if evidence surfaces; `—` analyses are explicitly skipped with a one-line reason. This table is the operationalization of the Dynamic Depth Rule referenced by the profiler and pre-idea skills.

## 3. Natural Characteristic vs. Defect (The Boundary)

**Do not confuse a natural statistical characteristic with a "dirty data error".**

*   **Extreme Long-tail (e.g., IP102 dataset):** This is a natural characteristic of real-world biology/internet traffic. It is *not* an error.
*   **High Variance/Noise (e.g., Econometrics, Financial data):** Massive noise is the natural state of the system. It is *not* a defect that needs "cleaning".
*   **Extreme Sparsity (e.g., Rare event detection):** Missing data (zeroes) is the actual signal.

**A defect/error** is a violation of the data's own structural or physical logic (e.g., a bounding box with negative width, a timestamp from the future, a corrupted file header).

## 4. Extracting Deep Characteristics via Meta-Attributes

Instead of checking "Are there missing bounding boxes?", use the meta-attributes to deduce deeper characteristics:

1.  **Identify the Core Signal:** Based on the continuity and structurality, what carries the actual "information"? (e.g., in text it's the sequence of discrete tokens; in radar it's the continuous wave amplitude).
2.  **Evaluate Sparsity of the Signal:** Is the core signal sparse? (e.g., rare anomaly events in a continuous time-series).
3.  **Identify Noise Sources:** What constitutes noise given the meta-attributes? (e.g., sensor drift in continuous data, misspellings in discrete text).
4.  **Distribution & Long-tail:** How are the discrete labels or continuous values distributed? Is there a severe long-tail effect?

## 5. Application to Unfamiliar Domains

If presented with an unfamiliar dataset (e.g., "quantum mechanics collision events"):
1.  **Do not panic or guess domain-specific terminology.**
2.  **Apply the framework:** It is likely *Sequential* (time of collision), *Continuous* (energy levels), and *Highly Sparse* (collisions are rare events in empty space).
3.  **Profile based on the framework:** Focus on analyzing the sparsity of the events and the distribution of the continuous energy values.

This approach guarantees robust, deep analysis without requiring hard-coded domain knowledge.
