"""
Converter base classes for Ouroboros.
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, List, Callable, Optional
from pathlib import Path

from ouroboros.core.adapter import ReaderBase, WriterBase, ConverterBase


class Converter(ConverterBase):
    """Base class for format converters.

    Converts data from one format to another using a reader and writer.
    Supports optional transformation functions.
    """

    formats: List[str] = []

    def __init__(self, reader: ReaderBase, writer: WriterBase, copy_fn: Optional[Callable] = None):
        """Initialize the converter.

        Args:
            reader: the source format reader
            writer: the destination format writer
            copy_fn: optional function to copy media files
        """
        super().__init__(reader, writer)
        self.copy_fn = copy_fn

    @classmethod
    def supports(cls, format_pair: str) -> bool:
        """Check if this converter supports the given format pair.

        Args:
            format_pair: format pair in the form "INPUT_OUTPUT" (e.g., "COCO_YOLO")

        Returns:
            True if the format pair is supported
        """
        return format_pair in cls.formats

    def convert(self, transform: Optional[Callable] = None) -> Dict[str, int]:
        """Convert data from source to destination format.

        Args:
            transform: optional transformation function to apply to each record

        Returns:
            dictionary with conversion statistics
        """
        count = 0
        errors = 0
        skipped = 0

        try:
            with self.writer:
                for record in self.reader.read_stream():
                    try:
                        if transform:
                            record = transform(record)

                        if record is None:
                            skipped += 1
                            continue

                        self.writer.write_stream([record])
                        count += 1

                    except Exception as e:
                        errors += 1

        except Exception as e:
            raise RuntimeError(f"Conversion failed: {e}")

        return {
            "converted": count,
            "errors": errors,
            "skipped": skipped,
        }


class BatchConverter(Converter):
    """Converter that operates in batch mode for efficiency.

    Useful for formats that require batch processing (like COCO).
    """

    def __init__(self, reader: ReaderBase, writer: WriterBase, batch_size: int = 100, **kwargs):
        """Initialize the batch converter.

        Args:
            reader: the source format reader
            writer: the destination format writer
            batch_size: number of records to process in a batch
            **kwargs: additional arguments
        """
        super().__init__(reader, writer, **kwargs)
        self.batch_size = batch_size
        self._batch: List[Dict[str, Any]] = []

    def convert(self, transform: Optional[Callable] = None) -> Dict[str, int]:
        """Convert data in batches.

        Args:
            transform: optional transformation function to apply to each record

        Returns:
            dictionary with conversion statistics
        """
        count = 0
        errors = 0
        skipped = 0

        try:
            with self.writer:
                for record in self.reader.read_stream():
                    try:
                        if transform:
                            record = transform(record)

                        if record is None:
                            skipped += 1
                            continue

                        self._batch.append(record)

                        if len(self._batch) >= self.batch_size:
                            self.writer.write_batch(self._batch)
                            count += len(self._batch)
                            self._batch = []

                    except Exception as e:
                        errors += 1

                if self._batch:
                    self.writer.write_batch(self._batch)
                    count += len(self._batch)

        except Exception as e:
            raise RuntimeError(f"Batch conversion failed: {e}")

        return {
            "converted": count,
            "errors": errors,
            "skipped": skipped,
        }


def ensure_folder_exists_and_is_clear(folder: Path) -> None:
    """Ensure a folder exists and is empty.

    Args:
        folder: path to the folder
    """
    import shutil
    folder = Path(folder)
    if folder.exists():
        shutil.rmtree(folder)
    folder.mkdir(parents=True, exist_ok=True)
