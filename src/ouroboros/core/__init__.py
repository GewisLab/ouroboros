"""
Ouroboros Core Module.

This module provides the core infrastructure for Ouroboros:
- labels: Unified data models for different annotation types
- registry: Plugin registry system for format adapters
- adapter: Base classes for Readers and Writers
- readers: Dataset reader classes
- annotation: Internal annotation data structures
- pipeline: Streaming data processing pipeline
- transforms: Coordinate and data transformation functions
"""

from ouroboros.core.labels import (
    LabelType,
    Modality,
    Attribute,
    Classification,
    Classifications,
    BBox,
    Detection,
    Detections,
    Keypoint,
    Keypoints,
    Polyline,
    Polylines,
    Segmentation,
    TemporalDetection,
    GeoLocation,
    Regression,
    NLPLabel,
    Entity,
    Entities,
    SFTRecord,
    Label,
)

from ouroboros.core.registry import (
    FormatInfo,
    ExporterRegistry,
    ImporterRegistry,
    exporter,
    importer,
)

from ouroboros.core.adapter import (
    StreamMode,
    Sample,
    ReaderBase,
    WriterBase,
    BatchWriterBase,
    ConverterBase,
    AdapterRegistry,
)

from ouroboros.core.readers import (
    BaseReader,
    StreamReader,
    BatchReader,
    UnlabeledReader,
    LabeledReader,
    ClassificationReader,
    DetectionReader,
    COCOReader,
    YOLOReader,
)

from ouroboros.core.annotation import (
    ShapeType,
    Attribute as AnnotationAttribute,
    AnnotationShape,
    Track,
    Tag,
    Frame,
    LabelRegistry,
    AnnotationIR,
    FrameCollection,
    convert_to_records,
)

from ouroboros.core.pipeline import (
    PipelineStep,
    Record,
    Filter,
    MapTransform,
    Pipeline,
    filter_by_area,
    filter_by_label,
    normalize_bbox,
    map_category_id,
    create_pipeline,
)

from ouroboros.core.transforms import (
    xywh_to_xyxy,
    xyxy_to_xywh,
    cxcywh_to_xyxy,
    xyxy_to_cxcywh,
    normalize_bbox as norm_bbox,
    denormalize_bbox,
    clip_bbox,
    filter_small_boxes,
    remap_category_ids,
    transform_bbox,
    rotate_bbox,
    scale_bbox,
    flip_bbox_horizontal,
    flip_bbox_vertical,
    compute_iou,
    CoordinateTransformer,
)

__all__ = [
    # Labels
    'LabelType',
    'Modality',
    'Attribute',
    'Classification',
    'Classifications',
    'BBox',
    'Detection',
    'Detections',
    'Keypoint',
    'Keypoints',
    'Polyline',
    'Polylines',
    'Segmentation',
    'TemporalDetection',
    'GeoLocation',
    'Regression',
    'NLPLabel',
    'Entity',
    'Entities',
    'SFTRecord',
    'Label',
    # Registry
    'FormatInfo',
    'ExporterRegistry',
    'ImporterRegistry',
    'exporter',
    'importer',
    # Adapters
    'StreamMode',
    'Sample',
    'ReaderBase',
    'WriterBase',
    'BatchWriterBase',
    'ConverterBase',
    'AdapterRegistry',
    # Readers
    'BaseReader',
    'StreamReader',
    'BatchReader',
    'UnlabeledReader',
    'LabeledReader',
    'ClassificationReader',
    'DetectionReader',
    'COCOReader',
    'YOLOReader',
    # Annotation
    'ShapeType',
    'AnnotationAttribute',
    'AnnotationShape',
    'Track',
    'Tag',
    'Frame',
    'LabelRegistry',
    'AnnotationIR',
    'FrameCollection',
    'convert_to_records',
    # Pipeline
    'PipelineStep',
    'Record',
    'Filter',
    'MapTransform',
    'Pipeline',
    'filter_by_area',
    'filter_by_label',
    'normalize_bbox',
    'map_category_id',
    'create_pipeline',
    # Transforms
    'xywh_to_xyxy',
    'xyxy_to_xywh',
    'cxcywh_to_xyxy',
    'xyxy_to_cxcywh',
    'denormalize_bbox',
    'clip_bbox',
    'filter_small_boxes',
    'remap_category_ids',
    'transform_bbox',
    'rotate_bbox',
    'scale_bbox',
    'flip_bbox_horizontal',
    'flip_bbox_vertical',
    'compute_iou',
    'CoordinateTransformer',
]
