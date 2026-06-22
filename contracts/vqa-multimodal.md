# VQA And Multimodal Contract

## Typical Sample Unit

- image plus question plus answer
- image plus instruction plus response
- multimodal conversation turn or conversation thread

## Common Minimum Requirements

- stable linkage between image and text
- clear role semantics for each textual field
- clear answer representation
- known missing-modality behavior
- consistent conversation or record granularity

## Pre-Idea Risk Signals

- many questions without aligned images
- many images without usable text
- shallow answer diversity
- instruction templates dominating true variation
- train and evaluation splits that overlap semantically

## Conversion Warning

Before converting into a target multimodal or instruction-tuning format, confirm:

- what constitutes one training sample
- whether dialogue history exists
- whether the target requires turns, roles, or metadata that the source lacks
