# CV Detection And Segmentation Contract

## Typical Sample Unit

- one image
- one image with one or more annotations

## Common Minimum Requirements

- stable image identity
- stable annotation identity or stable per-image annotation grouping
- known class vocabulary
- explicit geometry semantics
- image size available or recoverable

## Geometry Must Be Clear

An agent should not assume that a field called `bbox` is already valid for a target format.
It should confirm:

- `xywh` or `xyxy`
- absolute or normalized coordinates
- polygon or box semantics
- whether masks, polygons, and boxes can coexist

## Pre-Idea Risk Signals

- extreme class imbalance
- very few positive samples
- sparse annotations per image
- inconsistent annotation density across subsets
- poor image-to-label linkage

## Conversion Warning

Conversion to YOLO, COCO, or other standards should happen only after coordinate and class semantics are explicit.
