"""
Parquet format adapter for Ouroboros.

Parquet is a columnar storage format commonly used in HuggingFace datasets.
This module provides reading and writing support for Parquet files.
"""

import json
from typing import Dict, Any, List, Iterator, Optional
from pathlib import Path

from ouroboros.core.adapter import ReaderBase, WriterBase

try:
    import pyarrow as pa
    import pyarrow.parquet as pq

    HAS_PYARROW = True
except ImportError:
    HAS_PYARROW = False


class ParquetReader(ReaderBase):
    """Reader for Parquet format datasets.

    Parquet is a columnar format used by HuggingFace datasets.
    Each row contains fields like instruction, input, output, etc.
    """

    def __init__(
        self,
        dataset_dir: str,
        batch_size: int = 1000,
        **kwargs
    ):
        """Initialize Parquet reader.

        Args:
            dataset_dir: path to Parquet file or directory
            batch_size: number of rows to read per batch
            **kwargs: additional options
        """
        if not HAS_PYARROW:
            raise ImportError(
                "pyarrow is required for Parquet support. "
                "Install it with: pip install pyarrow"
            )

        super().__init__(dataset_dir=dataset_dir, **kwargs)
        self.batch_size = batch_size

    @property
    def format_name(self) -> str:
        return "parquet"

    def _find_data_files(self) -> List[Path]:
        """Find Parquet data files."""
        if self.path.is_file():
            return [self.path]

        parquet_files = list(self.path.glob("*.parquet"))
        if parquet_files:
            return parquet_files

        part_files = list(self.path.glob("part-*.parquet"))
        if part_files:
            return part_files

        return []

    def read_stream(self) -> Iterator[Dict[str, Any]]:
        """Read Parquet data as a stream of records.

        Yields:
            Dictionary representing a single record
        """
        data_files = self._find_data_files()
        if not data_files:
            raise FileNotFoundError(f"No Parquet file found in {self.path}")

        for data_file in data_files:
            table = pq.read_table(data_file)

            for batch in table.to_batches(self.batch_size):
                df = batch.to_pandas()

                for _, row in df.iterrows():
                    record = row.to_dict()
                    yield record


class ParquetWriter(WriterBase):
    """Writer for Parquet format datasets.

    Writes records in Parquet format for HuggingFace dataset compatibility.
    """

    def __init__(
        self,
        path: str,
        schema: Optional[List[str]] = None,
        **options
    ):
        """Initialize Parquet writer.

        Args:
            path: output directory path
            schema: optional list of field names
            **options: additional options
        """
        if not HAS_PYARROW:
            raise ImportError(
                "pyarrow is required for Parquet support. "
                "Install it with: pip install pyarrow"
            )

        super().__init__(path, **options)
        self.schema = schema
        self._records: List[Dict[str, Any]] = []

    @property
    def format_name(self) -> str:
        return "parquet"

    def setup(self) -> None:
        """Create output directory."""
        super().setup()
        self.path = Path(self.path)
        self.path.mkdir(parents=True, exist_ok=True)

    def write_stream(self, records: Iterator[Dict[str, Any]]) -> None:
        """Write records as Parquet format.

        Args:
            records: iterator of sample dictionaries
        """
        for record in records:
            self._records.append(record)

    def close(self) -> None:
        """Write the Parquet file."""
        if not self._records:
            return

        if not self._records:
            return

        table = pa.Table.from_pylist(self._records)

        output_path = self.path / "data.parquet"
        pq.write_table(table, output_path)


class HuggingFaceDatasetReader(ReaderBase):
    """Reader for HuggingFace dataset structure.

    Supports reading datasets saved in HuggingFace's dataset format,
    which typically includes:
    - dataset_info.json
    - data.parquet or data-*.parquet
    """

    def __init__(
        self,
        dataset_dir: str,
        split: Optional[str] = None,
        **kwargs
    ):
        """Initialize HuggingFace dataset reader.

        Args:
            dataset_dir: path to the dataset directory
            split: optional split name (train, test, validation)
            **kwargs: additional options
        """
        if not HAS_PYARROW:
            raise ImportError(
                "pyarrow is required for HuggingFace dataset support. "
                "Install it with: pip install pyarrow"
            )

        super().__init__(dataset_dir=dataset_dir, **kwargs)
        self.split = split

    @property
    def format_name(self) -> str:
        return "huggingface"

    def read_stream(self) -> Iterator[Dict[str, Any]]:
        """Read HuggingFace dataset as a stream.

        Yields:
            Dictionary representing a single record
        """
        dataset_info_path = self.path / "dataset_info.json"
        if dataset_info_path.exists():
            with open(dataset_info_path, 'r') as f:
                info = json.load(f)
        else:
            info = {}

        parquet_paths = list(self.path.glob("*.parquet"))
        if not parquet_paths:
            parquet_paths = list(self.path.glob("data-*.parquet"))

        if not parquet_paths:
            raise FileNotFoundError(
                f"No Parquet file found in {self.path}"
            )

        for parquet_path in parquet_paths:
            table = pq.read_table(parquet_path)
            for batch in table.to_batches(1000):
                df = batch.to_pandas()
                for _, row in df.iterrows():
                    yield row.to_dict()

    def get_dataset_info(self) -> Dict[str, Any]:
        """Get HuggingFace dataset information.

        Returns:
            dataset info dictionary
        """
        dataset_info_path = self.path / "dataset_info.json"
        if dataset_info_path.exists():
            with open(dataset_info_path, 'r') as f:
                return json.load(f)
        return {}


def parquet_to_alpaca(
    input_path: str,
    output_path: str,
) -> Dict[str, Any]:
    """Convert Parquet format to Alpaca format.

    Args:
        input_path: path to Parquet file
        output_path: path to output Alpaca JSON file

    Returns:
        conversion statistics
    """
    from ouroboros.formats.alpaca import AlpacaWriter

    input_p = Path(input_path)
    output_p = Path(output_path)

    reader = ParquetReader(input_p)
    writer = AlpacaWriter(str(output_p.parent), output_file=output_p.name)

    count = 0
    with writer:
        for record in reader.read_stream():
            alpaca_record = {
                'instruction': record.get('instruction', ''),
                'input': record.get('input', ''),
                'output': record.get('output', ''),
            }
            if alpaca_record['instruction']:
                writer.write_stream([alpaca_record])
                count += 1

    return {'converted': count, 'output_file': str(output_p)}


def alpaca_to_parquet(
    input_path: str,
    output_path: str,
) -> Dict[str, Any]:
    """Convert Alpaca format to Parquet format.

    Args:
        input_path: path to Alpaca JSON file
        output_path: path to output Parquet file

    Returns:
        conversion statistics
    """
    from ouroboros.formats.alpaca import AlpacaReader

    input_p = Path(input_path)
    output_p = Path(output_path)

    reader = AlpacaReader(input_p)
    writer = ParquetWriter(str(output_p.parent))

    count = 0
    with writer:
        for record in reader.read_stream():
            writer.write_stream([record])
            count += 1

    return {'converted': count, 'output_file': str(output_p)}
