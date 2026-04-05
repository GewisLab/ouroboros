"""
Pipeline module for Ouroboros.

Provides streaming data processing pipeline with transforms and filters.
Supports both sequential and parallel processing modes.
"""

from typing import Dict, Any, List, Iterator, Callable, Optional, Union, TypeVar, Generic
from enum import Enum

from ouroboros.core.parallel import (
    parallel_map,
    process_map,
    get_default_workers,
    BatchProcessor,
)

T = TypeVar('T')


class PipelineStep(str, Enum):
    """Types of pipeline steps."""
    READ = "read"
    FILTER = "filter"
    MAP = "map"
    TRANSFORM = "transform"
    WRITE = "write"


class Record:
    """A record in the pipeline.

    Represents a single data record with metadata and payload.
    """

    def __init__(
        self,
        data: Dict[str, Any],
        metadata: Optional[Dict[str, Any]] = None
    ):
        """Initialize a record.

        Args:
            data: the record data
            metadata: optional metadata
        """
        self.data = data
        self.metadata = metadata or {}
        self._errors: List[str] = []

    @property
    def id(self) -> Any:
        """Get the record ID."""
        return self.data.get('id')

    @property
    def filepath(self) -> Optional[str]:
        """Get the file path if available."""
        return self.data.get('file_name') or self.data.get('filepath')

    def add_error(self, error: str) -> None:
        """Add an error message to the record."""
        self._errors.append(error)

    @property
    def errors(self) -> List[str]:
        """Get all error messages."""
        return self._errors

    def has_errors(self) -> bool:
        """Check if the record has errors."""
        return len(self._errors) > 0

    def to_dict(self) -> Dict[str, Any]:
        """Convert record to dictionary."""
        return {
            'data': self.data,
            'metadata': self.metadata,
            'errors': self._errors,
        }


class Filter:
    """Filter function for pipeline records.

    Can be used as a callable or decorator.
    """

    def __init__(self, predicate: Callable[[Dict[str, Any]], bool]):
        """Initialize the filter.

        Args:
            predicate: function that returns True if record should be kept
        """
        self.predicate = predicate

    def __call__(self, record: Dict[str, Any]) -> bool:
        """Apply the filter.

        Args:
            record: the record to filter

        Returns:
            True if the record should be kept
        """
        return self.predicate(record)


class MapTransform:
    """Map transformation for pipeline records.

    Transforms each record into a new record.
    """

    def __init__(self, transform_fn: Callable[[Dict[str, Any]], Dict[str, Any]]):
        """Initialize the transform.

        Args:
            transform_fn: function that transforms a record
        """
        self.transform_fn = transform_fn

    def __call__(self, record: Dict[str, Any]) -> Dict[str, Any]:
        """Apply the transform.

        Args:
            record: the record to transform

        Returns:
            transformed record
        """
        return self.transform_fn(record)


def filter_by_area(min_area: float = 0) -> Filter:
    """Create a filter that filters records by annotation area.

    Args:
        min_area: minimum area threshold

    Returns:
        Filter function
    """
    def predicate(record: Dict[str, Any]) -> bool:
        for ann in record.get('annotations', []):
            if hasattr(ann, 'area') and ann.area is not None:
                if ann.area < min_area:
                    return False
        return True

    return Filter(predicate)


def filter_by_label(labels: List[str]) -> Filter:
    """Create a filter that filters records by label.

    Args:
        labels: list of allowed labels

    Returns:
        Filter function
    """
    allowed = set(labels)

    def predicate(record: Dict[str, Any]) -> bool:
        for ann in record.get('annotations', []):
            if hasattr(ann, 'label') and ann.label in allowed:
                return True
        return False

    return Filter(predicate)


def normalize_bbox(img_width: int, img_height: int) -> MapTransform:
    """Create a transform that normalizes bounding boxes.

    Args:
        img_width: image width
        img_height: image height

    Returns:
        MapTransform function
    """
    def transform(record: Dict[str, Any]) -> Dict[str, Any]:
        for ann in record.get('annotations', []):
            if hasattr(ann, 'bounding_box') and ann.bounding_box:
                bbox = ann.bounding_box
                if len(bbox) == 4:
                    ann.bounding_box = [
                        bbox[0] / img_width,
                        bbox[1] / img_height,
                        bbox[2] / img_width,
                        bbox[3] / img_height,
                    ]
        return record

    return MapTransform(transform)


def map_category_id(category_map: Dict[int, int]) -> MapTransform:
    """Create a transform that maps category IDs.

    Args:
        category_map: dictionary mapping old category IDs to new ones

    Returns:
        MapTransform function
    """
    def transform(record: Dict[str, Any]) -> Dict[str, Any]:
        for ann in record.get('annotations', []):
            if hasattr(ann, 'category_id') and ann.category_id in category_map:
                ann.category_id = category_map[ann.category_id]
        return record

    return MapTransform(transform)


class Pipeline:
    """Streaming data processing pipeline.

    A pipeline consists of a reader, optional filters/transforms, and a writer.
    Records are processed one at a time to support large datasets.

    Supports parallel processing with configurable worker count.
    """

    def __init__(
        self,
        num_workers: int = 1,
        use_threads: bool = False,
        chunk_size: int = 1,
    ):
        """Initialize the pipeline.

        Args:
            num_workers: number of parallel workers (1 = sequential)
            use_threads: use threads instead of processes
            chunk_size: number of records to process per chunk
        """
        self._steps: List[tuple] = []
        self._num_workers = num_workers
        self._use_threads = use_threads
        self._chunk_size = chunk_size
        self._batch_size = 32
        self._stats = {
            'processed': 0,
            'filtered': 0,
            'errors': 0,
        }

    def read(self, reader, **options) -> 'Pipeline':
        """Add a reader step to the pipeline.

        Args:
            reader: the reader instance or class
            **options: reader options

        Returns:
            self for chaining
        """
        self._steps.append((PipelineStep.READ, reader, options))
        return self

    def filter(self, filter_fn: Callable) -> 'Pipeline':
        """Add a filter step to the pipeline.

        Args:
            filter_fn: filter function or Filter instance

        Returns:
            self for chaining
        """
        self._steps.append((PipelineStep.FILTER, filter_fn, None))
        return self

    def map(self, transform_fn: Callable) -> 'Pipeline':
        """Add a map/transform step to the pipeline.

        Args:
            transform_fn: transformation function or MapTransform instance

        Returns:
            self for chaining
        """
        self._steps.append((PipelineStep.MAP, transform_fn, None))
        return self

    def write(self, writer, **options) -> 'Pipeline':
        """Add a writer step to the pipeline.

        Args:
            writer: the writer instance or class
            **options: writer options

        Returns:
            self for chaining
        """
        self._steps.append((PipelineStep.WRITE, writer, options))
        return self

    def set_parallel(
        self,
        num_workers: int = None,
        use_threads: bool = False,
        chunk_size: int = 1,
    ) -> 'Pipeline':
        """Configure parallel processing.

        Args:
            num_workers: number of workers (None = use CPU count - 1)
            use_threads: use threads instead of processes
            chunk_size: records per chunk

        Returns:
            self for chaining
        """
        if num_workers is None:
            num_workers = get_default_workers()
        self._num_workers = num_workers
        self._use_threads = use_threads
        self._chunk_size = chunk_size
        return self

    def _apply_filters(
        self,
        record: Dict[str, Any],
        filters: List[Callable],
    ) -> bool:
        """Apply filters to a record.

        Args:
            record: the record to filter
            filters: list of filter functions

        Returns:
            True if record passes all filters
        """
        for f in filters:
            if isinstance(f, Filter):
                if not f.predicate(record):
                    return False
            else:
                if not f(record):
                    return False
        return True

    def _apply_transforms(
        self,
        record: Dict[str, Any],
        transforms: List[Callable],
    ) -> Dict[str, Any]:
        """Apply transforms to a record.

        Args:
            record: the record to transform
            transforms: list of transform functions

        Returns:
            transformed record
        """
        for t in transforms:
            if isinstance(t, MapTransform):
                record = t.transform_fn(record)
            else:
                record = t(record)
        return record

    def execute(self) -> Dict[str, int]:
        """Execute the pipeline.

        Returns:
            dictionary with processing statistics
        """
        reader = None
        writer = None
        filters = []
        transforms = []

        for step_type, step_data, options in self._steps:
            if step_type == PipelineStep.READ:
                reader = step_data
            elif step_type == PipelineStep.FILTER:
                filters.append(step_data)
            elif step_type == PipelineStep.MAP:
                transforms.append(step_data)
            elif step_type == PipelineStep.WRITE:
                writer = step_data

        if reader is None:
            raise ValueError("Pipeline must have a reader")

        if writer is None:
            raise ValueError("Pipeline must have a writer")

        writer_instance = writer

        reader = None
        for step_type, step_data, _ in self._steps:
            if step_type == PipelineStep.READ:
                reader = step_data
                break

        if reader is None:
            raise ValueError("Pipeline must have a reader")

        if self._num_workers > 1:
            self._execute_parallel(writer_instance, filters, transforms, reader)
        else:
            self._execute_sequential(writer_instance, filters, transforms, reader)

        return self._stats.copy()

    def _execute_sequential(
        self,
        writer_instance,
        filters: List[Callable],
        transforms: List[Callable],
        reader,
    ) -> None:
        """Execute pipeline sequentially.

        Args:
            writer_instance: the writer to write to
            filters: list of filter functions
            transforms: list of transform functions
            reader: the reader to read from
        """
        with writer_instance:
            for record in reader.read_stream():
                self._stats['processed'] += 1

                if not self._apply_filters(record, filters):
                    self._stats['filtered'] += 1
                    continue

                record = self._apply_transforms(record, transforms)

                try:
                    writer_instance.write_stream([record])
                except Exception:
                    self._stats['errors'] += 1

    def _process_batch(
        self,
        batch: List[Dict[str, Any]],
        filters: List[Callable],
        transforms: List[Callable],
    ) -> List[Optional[Dict[str, Any]]]:
        """Process a batch of records.

        Args:
            batch: list of records to process
            filters: list of filter functions
            transforms: list of transform functions

        Returns:
            list of processed records (None for filtered records)
        """
        results = []
        for record in batch:
            if not self._apply_filters(record, filters):
                results.append(None)
            else:
                record = self._apply_transforms(record, transforms)
                results.append(record)
        return results

    def _execute_parallel(
        self,
        writer_instance,
        filters: List[Callable],
        transforms: List[Callable],
        reader,
    ) -> None:
        """Execute pipeline in parallel.

        Args:
            writer_instance: the writer to write to
            filters: list of filter functions
            transforms: list of transform functions
            reader: the reader to read from
        """
        def process_record(record):
            if not self._apply_filters(record, filters):
                return None
            return self._apply_transforms(record, transforms)

        with writer_instance:
            batch = []
            for record in reader.read_stream():
                self._stats['processed'] += 1
                batch.append(record)

                if len(batch) >= self._batch_size:
                    processed = parallel_map(
                        process_record,
                        batch,
                        num_workers=self._num_workers,
                        chunk_size=self._chunk_size,
                        use_threads=self._use_threads,
                    )
                    for result in processed:
                        if result is not None:
                            try:
                                writer_instance.write_stream([result])
                            except Exception:
                                self._stats['errors'] += 1
                        else:
                            self._stats['filtered'] += 1
                    batch = []

            if batch:
                processed = parallel_map(
                    process_record,
                    batch,
                    num_workers=self._num_workers,
                    chunk_size=self._chunk_size,
                    use_threads=self._use_threads,
                )
                for result in processed:
                    if result is not None:
                        try:
                            writer_instance.write_stream([result])
                        except Exception:
                            self._stats['errors'] += 1
                    else:
                        self._stats['filtered'] += 1


def create_pipeline(
    src_format: str,
    dst_format: str,
    input_path: str,
    output_path: str,
    categories: Optional[List[Dict[str, Any]]] = None,
    filters: Optional[List[Callable]] = None,
    transforms: Optional[List[Callable]] = None,
) -> Pipeline:
    """Create a conversion pipeline.

    Args:
        src_format: source format name
        dst_format: destination format name
        input_path: input path
        output_path: output path
        categories: list of category dictionaries
        filters: list of filter functions
        transforms: list of transform functions

    Returns:
        Pipeline instance
    """
    from ouroboros.formats.coco import COCOReader, COCOWriter
    from ouroboros.formats.yolo import YOLOReader, YOLOWriter
    from ouroboros.formats.cvat import CVATReader, CVATWriter

    format_readers = {
        'coco': COCOReader,
        'yolo': YOLOReader,
        'cvat': CVATReader,
    }

    format_writers = {
        'coco': COCOWriter,
        'yolo': YOLOWriter,
        'cvat': CVATWriter,
    }

    reader_cls = format_readers.get(src_format.lower())
    writer_cls = format_writers.get(dst_format.lower())

    if reader_cls is None:
        raise ValueError(f"Unknown source format: {src_format}")

    if writer_cls is None:
        raise ValueError(f"Unknown destination format: {dst_format}")

    reader = reader_cls(input_path)

    if dst_format.lower() == 'coco':
        writer = writer_cls(output_path, categories=categories or [])
    elif dst_format.lower() == 'yolo':
        class_names = [c.get('name', c.get('supercategory', f'class_{i}'))
                       for i, c in enumerate(categories or [])]
        writer = writer_cls(output_path, classes=class_names)
    else:
        label_names = [c.get('name', c.get('supercategory', f'class_{i}'))
                       for i, c in enumerate(categories or [])]
        writer = writer_cls(output_path, labels=label_names)

    pipeline = Pipeline()
    pipeline.read(reader)

    if filters:
        for f in filters:
            pipeline.filter(f)

    if transforms:
        for t in transforms:
            pipeline.map(t)

    pipeline.write(writer)

    return pipeline
