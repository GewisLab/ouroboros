# Text Dataset Contract

## Typical Sample Unit

- one document
- one sentence pair
- one instruction-response pair
- one conversation example

## Common Minimum Requirements

- known sample granularity
- explicit field roles
- stable encoding assumptions
- label semantics if supervised
- split metadata if evaluation matters

## Pre-Idea Risk Signals

- extremely short or repetitive content
- weak label diversity
- severe class skew
- duplicated prompts or responses
- contamination between train and evaluation data

## Conversion Warning

Before converting into a target text format, confirm:

- whether turns are single or multi-turn
- whether labels, responses, and context are structurally distinct
- whether the target format expects fields missing from the source
