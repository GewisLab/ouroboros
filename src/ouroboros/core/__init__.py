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

P0 Refactoring Components:
- base: BaseConverter ABC for format converters
- exceptions: Unified exception hierarchy
- universal: UniversalDataset intermediate representation
- stream: StreamManager for streaming processing
"""

from ouroboros.core.exceptions import (
    OuroborosError,
    DependencyError,
    FormatError,
    ValidationError,
    SchemaError,
    PluginError,
    PipelineError,
    ConversionError,
    StreamError,
    RegistryError,
)

from ouroboros.core.base import (
    BaseConverter,
    UniversalDataset,
)

from ouroboros.core.universal import (
    UniversalDataset,
    create_empty_dataset,
)

from ouroboros.core.stream import (
    StreamManager,
    Pipeline,
    create_pipeline,
)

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
    ConverterRegistry,
    exporter,
    importer,
    converter,
    converter_registry,
)

from ouroboros.core.pipeline_config import (
    PipelineConfig,
    PipelineStep,
    LoadStepParams,
    FilterStepParams,
    TransformStepParams,
    SaveStepParams,
    load_pipeline_config,
    create_pipeline_config,
)

from ouroboros.core.pipeline_executor import (
    PipelineExecutor,
    execute_pipeline,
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
    # P0 Refactoring - Core
    'OuroborosError',
    'DependencyError',
    'FormatError',
    'ValidationError',
    'SchemaError',
    'PluginError',
    'PipelineError',
    'ConversionError',
    'StreamError',
    'RegistryError',
    'BaseConverter',
    'UniversalDataset',
    'create_empty_dataset',
    'StreamManager',
    'create_pipeline',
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
    'ConverterRegistry',
    'exporter',
    'importer',
    'converter',
    'converter_registry',
    # P2 Pipeline
    'PipelineConfig',
    'PipelineStep',
    'LoadStepParams',
    'FilterStepParams',
    'TransformStepParams',
    'SaveStepParams',
    'load_pipeline_config',
    'create_pipeline_config',
    'PipelineExecutor',
    'execute_pipeline',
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
