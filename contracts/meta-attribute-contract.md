# Meta-Attribute Data Contract

This contract defines the core cognitive framework for analyzing datasets in Ouroboros. It replaces rigid domain-specific templates (like CV, NLP, Tabular) with a dynamic, meta-attribute-based approach.

## 1. The Core Principle: Discard Domain Assumptions

Do not start by asking "Is this a Computer Vision or an NLP dataset?". 
Start by asking: "What are the structural, continuous, spatio-temporal, and density properties of this data?"

By analyzing data through its meta-attributes, you can accurately profile *any* dataset—whether it's autonomous driving point clouds, atmospheric pollution sensor readings, LLM instruction pairs, or standard CV bounding boxes.

## 2. Meta-Attribute Dimensions

When evaluating any dataset, assess it across these four primary dimensions:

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

## 3. Extracting Deep Characteristics via Meta-Attributes

Instead of checking "Are there missing bounding boxes?", use the meta-attributes to deduce deeper characteristics:

1.  **Identify the Core Signal:** Based on the continuity and structurality, what carries the actual "information"? (e.g., in text it's the sequence of discrete tokens; in radar it's the continuous wave amplitude).
2.  **Evaluate Sparsity of the Signal:** Is the core signal sparse? (e.g., rare anomaly events in a continuous time-series).
3.  **Identify Noise Sources:** What constitutes noise given the meta-attributes? (e.g., sensor drift in continuous data, misspellings in discrete text).
4.  **Distribution & Long-tail:** How are the discrete labels or continuous values distributed? Is there a severe long-tail effect?

## 4. Application to Unfamiliar Domains

If presented with an unfamiliar dataset (e.g., "quantum mechanics collision events"):
1.  **Do not panic or guess domain-specific terminology.**
2.  **Apply the framework:** It is likely *Sequential* (time of collision), *Continuous* (energy levels), and *Highly Sparse* (collisions are rare events in empty space).
3.  **Profile based on the framework:** Focus on analyzing the sparsity of the events and the distribution of the continuous energy values.

This approach guarantees robust, deep analysis without requiring hard-coded domain knowledge.
