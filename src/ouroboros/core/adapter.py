"""
Base interfaces for Ouroboros adapters.

This module provides the abstract base classes for Readers and Writers,
based on the Adapter pattern with streaming support.
"""

import threading
import queue
from abc import ABC, abstractmethod
from typing import Dict, Any, List, Iterable, Iterator, Optional, Type
from pathlib import Path
from enum import Enum

from ouroboros.core.labels import Label, Detection, Detections, Classification


class StreamMode(str, Enum):
    """Streaming mode for data processing."""
    SINGLE = "single"      # Single file mode
    BATCH = "batch"       # Batch mode
    STREAM = "stream"     # Continuous stream


class Sample(ABC):
    """Abstract base class representing a single sample in a dataset.

    A sample contains media information (file path, URL, etc.) and
    associated labels (annotations).
    """

    @property
    @abstractmethod
    def id(self) -> Any:
        """Return the unique identifier of the sample."""
        pass

    @property
    @abstractmethod
    def filepath(self) -> str:
        """Return the path to the media file."""
        pass

    @property
    @abstractmethod
    def metadata(self) -> Dict[str, Any]:
        """Return metadata about the sample (dimensions, duration, etc.)."""
        pass

    @abstractmethod
    def get_label(self, field: str) -> Optional[Label]:
        """Get a label by field name."""
        pass

    @abstractmethod
    def set_label(self, field: str, label: Label) -> None:
        """Set a label by field name."""
        pass

    @abstractmethod
    def to_dict(self) -> Dict[str, Any]:
        """Convert sample to dictionary."""
        pass


class ReaderBase(ABC):
    """Abstract base class for format readers.

    Readers are responsible for reading data from a specific format
    and yielding Records (or Samples) in a streaming fashion.
    """

    def __init__(self, path: str, **options):
        """Initialize the reader.

        Args:
            path: path to the data source
            **options: additional format-specific options
        """
        self.path = Path(path)
        self.options = options
        self._verify_path()

    def _verify_path(self) -> None:
        """Verify that the path exists and is accessible."""
        if not self.path.exists():
            raise FileNotFoundError(f"Path not found: {self.path}")

    @property
    @abstractmethod
    def format_name(self) -> str:
        """Return the format name."""
        pass

    @abstractmethod
    def read_stream(self) -> Iterator[Dict[str, Any]]:
        """Read data as a stream of dictionaries.

        Yields:
            Dictionary representing a single record/sample
        """
        pass

    def read_all(self) -> List[Dict[str, Any]]:
        """Read all data into memory.

        Default implementation uses read_stream().
        For large datasets, override with streaming-aware implementation.
        """
        return list(self.read_stream())

    def __iter__(self) -> Iterator[Dict[str, Any]]:
        """Make the reader iterable."""
        return self.read_stream()


class WriterBase(ABC):
    """Abstract base class for format writers.

    Writers are responsible for writing data from Records (or Samples)
    to a specific format in a streaming fashion.
    """

    def __init__(self, path: str, **options):
        """Initialize the writer.

        Args:
            path: path to the output destination
            **options: additional format-specific options
        """
        self.path = Path(path)
        self.options = options
        self._created = False

    @property
    @abstractmethod
    def format_name(self) -> str:
        """Return the format name."""
        pass

    @abstractmethod
    def write_stream(self, records: Iterable[Dict[str, Any]]) -> None:
        """Write records as a stream.

        Args:
            records: iterable of dictionaries representing records
        """
        pass

    def write_all(self, records: List[Dict[str, Any]]) -> None:
        """Write all records at once.

        Default implementation uses write_stream().
        """
        self.write_stream(iter(records))

    def setup(self) -> None:
        """Perform any necessary setup before writing.

        Called automatically when used as a context manager.
        """
        self._created = True

    def close(self) -> None:
        """Perform any necessary cleanup after writing.

        Called automatically when used as a context manager.
        """
        pass

    def __enter__(self):
        self.setup()
        return self

    def __exit__(self, *args):
        self.close()


class BatchWriterBase(WriterBase):
    """Base class for writers that operate in batch mode.

    Some formats require batch processing (e.g., COCO JSON needs all
    annotations before writing). This class provides a buffer mechanism.
    """

    def __init__(self, path: str, batch_size: int = 100, **options):
        """Initialize the batch writer.

        Args:
            path: path to the output destination
            batch_size: number of records to buffer before writing
            **options: additional format-specific options
        """
        super().__init__(path, **options)
        self.batch_size = batch_size
        self._buffer: List[Dict[str, Any]] = []

    @abstractmethod
    def write_batch(self, batch: List[Dict[str, Any]]) -> None:
        """Write a batch of records.

        Args:
            batch: list of dictionaries representing records
        """
        pass

    def write_stream(self, records: Iterable[Dict[str, Any]]) -> None:
        """Write records in batches.

        Buffers records and writes when batch_size is reached or when
        the stream is exhausted.
        """
        for record in records:
            self._buffer.append(record)
            if len(self._buffer) >= self.batch_size:
                self.write_batch(self._buffer)
                self._buffer = []

        if self._buffer:
            self.write_batch(self._buffer)
            self._buffer = []


class ConverterBase(ABC):
    """Abstract base class for format converters.

    A converter combines a Reader and Writer to transform data from
    one format to another, potentially with transformations in between.
    """

    def __init__(self, reader: ReaderBase, writer: WriterBase):
        """Initialize the converter.

        Args:
            reader: the source format reader
            writer: the destination format writer
        """
        self.reader = reader
        self.writer = writer

    @property
    def src_format(self) -> str:
        """Return the source format name."""
        return self.reader.format_name

    @property
    def dst_format(self) -> str:
        """Return the destination format name."""
        return self.writer.format_name

    def convert(self, transform=None) -> Dict[str, int]:
        """Convert data from source to destination format.

        Args:
            transform: optional transformation function to apply to each record

        Returns:
            dictionary with conversion statistics
        """
        count = 0
        errors = 0

        with self.writer:
            for record in self.reader.read_stream():
                try:
                    if transform:
                        record = transform(record)
                    if record is not None:
                        self.writer.write_stream([record])
                        count += 1
                except Exception as e:
                    errors += 1

        return {
            "converted": count,
            "errors": errors,
        }


class AdapterRegistry:
    """Registry for format adapters (readers and writers).

    Provides a centralized way to access readers and writers by format name.
    """

    _readers: Dict[str, Type[ReaderBase]] = {}
    _writers: Dict[str, Type[WriterBase]] = {}

    @classmethod
    def register_reader(cls, format_name: str, reader_cls: Type[ReaderBase]) -> None:
        """Register a reader for a format."""
        cls._readers[format_name.lower()] = reader_cls

    @classmethod
    def register_writer(cls, format_name: str, writer_cls: Type[WriterBase]) -> None:
        """Register a writer for a format."""
        cls._writers[format_name.lower()] = writer_cls

    @classmethod
    def get_reader(cls, format_name: str) -> Type[ReaderBase]:
        """Get a reader class by format name."""
        fmt = format_name.lower()
        if fmt not in cls._readers:
            raise ValueError(
                f"Unknown format: {format_name}. "
                f"Available readers: {list(cls._readers.keys())}"
            )
        return cls._readers[fmt]

    @classmethod
    def get_writer(cls, format_name: str) -> Type[WriterBase]:
        """Get a writer class by format name."""
        fmt = format_name.lower()
        if fmt not in cls._writers:
            raise ValueError(
                f"Unknown format: {format_name}. "
                f"Available writers: {list(cls._writers.keys())}"
            )
        return cls._writers[fmt]

    @classmethod
    def supported_readers(cls) -> List[str]:
        """List all supported reader formats."""
        return list(cls._readers.keys())

    @classmethod
    def supported_writers(cls) -> List[str]:
        """List all supported writer formats."""
        return list(cls._writers.keys())

    @classmethod
    def supported_formats(cls) -> Dict[str, Dict[str, bool]]:
        """List all supported formats with reader/writer availability."""
        all_formats = set(cls._readers.keys()) | set(cls._writers.keys())
        return {
            fmt: {
                "reader": fmt in cls._readers,
                "writer": fmt in cls._writers,
            }
            for fmt in all_formats
        }


class ThreadSafeWriter:
    """线程安全的写封装 - 支持多进程并发写入

    通过写队列 + 后台 flush 线程实现线程安全。
    解决多进程并发写同一文件时的数据竞争问题。

    Usage:
        writer = COCOWriter(output_path, categories=...)
        safe_writer = ThreadSafeWriter(writer, queue_size=1000)
        safe_writer.start()

        # 并行写入
        for record in records:
            safe_writer.write(record)

        safe_writer.close()
    """

    def __init__(self, writer: WriterBase, queue_size: int = 1000):
        """初始化线程安全写封装

        Args:
            writer: 底层的 Writer 实例
            queue_size: 写队列大小
        """
        self.writer = writer
        self.queue: queue.Queue = queue.Queue(maxsize=queue_size)
        self._closed = False
        self._worker_thread: Optional[threading.Thread] = None
        self._stats = {'written': 0, 'errors': 0}

    def start(self) -> 'ThreadSafeWriter':
        """启动后台 flush 线程"""
        self._worker_thread = threading.Thread(target=self._flush_worker, daemon=True)
        self._worker_thread.start()
        return self

    def write(self, record: Dict[str, Any]) -> None:
        """写入单条记录（非阻塞）

        Args:
            record: 要写入的记录
        """
        if self._closed:
            raise RuntimeError("Cannot write to closed writer")
        self.queue.put(record)

    def write_batch(self, batch: List[Dict[str, Any]]) -> None:
        """写入一批记录（非阻塞）

        Args:
            batch: 要写入的记录列表
        """
        for record in batch:
            self.write(record)

    def _flush_worker(self) -> None:
        """后台 flush 线程 - 从队列取出数据并写入"""
        pending = []

        while not self._closed or not self.queue.empty():
            try:
                record = self.queue.get(timeout=0.1)
                pending.append(record)

                if len(pending) >= self.writer.batch_size:
                    self._write_pending(pending)
                    pending = []

            except queue.Empty:
                if pending:
                    self._write_pending(pending)
                    pending = []

        if pending:
            self._write_pending(pending)

        self.writer.close()

    def _write_pending(self, pending: List[Dict[str, Any]]) -> None:
        """写入待处理的数据"""
        try:
            self.writer.write_batch(pending)
            self._stats['written'] += len(pending)
        except Exception:
            self._stats['errors'] += len(pending)

    def close(self) -> None:
        """关闭写封装"""
        self._closed = True
        if self._worker_thread:
            self._worker_thread.join(timeout=5.0)

    def get_stats(self) -> Dict[str, int]:
        """获取写统计"""
        return self._stats.copy()
