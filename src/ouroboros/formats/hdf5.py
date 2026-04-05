"""
HDF5 format adapter for Ouroboros.

Provides read/write support for HDF5 (.h5, .hdf5) files.
Useful for handling large scientific datasets and tensor collections.
"""

import json
from typing import Dict, Any, List, Iterator, Optional, Union
from pathlib import Path

from ouroboros.core.adapter import ReaderBase, WriterBase


class HDF5Reader(ReaderBase):
    """Reader for HDF5 (.h5, .hdf5) files.

    Supports reading datasets with various types and structures.
    """

    def __init__(
        self,
        path: str,
        dataset_path: Optional[str] = None,
        keys: Optional[List[str]] = None,
    ):
        """Initialize the HDF5 reader.

        Args:
            path: path to the HDF5 file
            dataset_path: specific dataset path to read (None = all datasets)
            keys: list of specific keys to read (None = all keys)
        """
        super().__init__()
        self.path = Path(path)
        self.dataset_path = dataset_path
        self.keys = keys

    def _get_all_datasets(self, h5file) -> List[str]:
        """Get list of all dataset paths.

        Args:
            h5file: h5py file object

        Returns:
            list of dataset paths
        """
        datasets = []

        def visit_func(name, obj):
            if hasattr(obj, 'shape'):
                datasets.append(name)

        h5file.visititems(visit_func)
        return datasets

    def read_stream(self) -> Iterator[Dict[str, Any]]:
        """Stream HDF5 dataset records.

        Yields:
            Dictionary with dataset data and metadata
        """
        try:
            import h5py
        except ImportError:
            raise ImportError("h5py is required for HDF5 format support")

        with h5py.File(self.path, "r") as f:
            if self.dataset_path:
                yield self._read_dataset(f, self.dataset_path)
            elif self.keys:
                for key in self.keys:
                    yield self._read_dataset(f, key)
            else:
                datasets = self._get_all_datasets(f)
                for path in datasets:
                    yield self._read_dataset(f, path)

    def _read_dataset(self, h5file, path: str) -> Dict[str, Any]:
        """Read a single dataset.

        Args:
            h5file: h5py file object
            path: dataset path

        Returns:
            dictionary with dataset data and metadata
        """
        import numpy as np

        dataset = h5file[path]
        data = dataset[:]

        result = {
            "path": path,
            "shape": dataset.shape,
            "dtype": str(dataset.dtype),
        }

        if isinstance(data, np.ndarray):
            if data.size < 1000:
                result["data"] = data.tolist()
            else:
                result["data"] = data[0:10].tolist()
                result["truncated"] = True

        if dataset.attrs:
            result["attrs"] = dict(dataset.attrs)

        return result

    def read_all(self) -> List[Dict[str, Any]]:
        """Read all datasets.

        Returns:
            List of all dataset records
        """
        return list(self.read_stream())


class HDF5Writer(WriterBase):
    """Writer for HDF5 files."""

    def __init__(
        self,
        path: str,
        compression: Optional[str] = None,
        compression_level: int = 4,
    ):
        """Initialize the HDF5 writer.

        Args:
            path: path to output HDF5 file
            compression: compression type ('gzip', 'lzf', etc.)
            compression_level: compression level (0-9)
        """
        super().__init__()
        self.path = Path(path)
        self.compression = compression
        self.compression_level = compression_level
        self._datasets: Dict[str, Any] = {}
        self._attrs: Dict[str, Dict[str, Any]] = {}
        self._record_count = 0

    def write_stream(self, records: List[Dict[str, Any]]) -> None:
        """Write HDF5 dataset records.

        Args:
            records: list of records with 'path' and 'data' fields
        """
        try:
            import h5py
            import numpy as np
        except ImportError:
            raise ImportError("h5py is required for HDF5 format support")

        for record in records:
            path = record.get("path", f"dataset_{self._record_count}")
            data = record.get("data")

            if data is None:
                continue

            if not isinstance(data, np.ndarray):
                data = np.array(data)

            self._datasets[path] = data

            if "attrs" in record:
                self._attrs[path] = record["attrs"]

            self._record_count += 1

    def __enter__(self):
        """Context manager entry."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        if exc_type is None and self._datasets:
            import h5py

            with h5py.File(self.path, "w") as f:
                for path, data in self._datasets.items():
                    if self.compression:
                        f.create_dataset(
                            path,
                            data=data,
                            compression=self.compression,
                            compression_opts=self.compression_level,
                        )
                    else:
                        f.create_dataset(path, data=data)

                    if path in self._attrs:
                        for key, value in self._attrs[path].items():
                            f[path].attrs[key] = value

        return False


def hdf5_to_json(
    input_path: str,
    output_path: str,
    max_items: int = 1000,
) -> Dict[str, Any]:
    """Convert HDF5 to JSON.

    Args:
        input_path: path to HDF5 file
        output_path: path to output JSON file
        max_items: maximum items per array to save

    Returns:
        dictionary with conversion statistics
    """
    reader = HDF5Reader(input_path)
    records = reader.read_all()

    output_data = {}
    for record in records:
        path = record["path"]
        data = record.get("data")

        if isinstance(data, list) and len(data) > max_items:
            data = data[:max_items]
            data.append(f"... (truncated from {len(data)})")

        output_data[path] = {
            "shape": record["shape"],
            "dtype": record["dtype"],
            "data": data,
        }

        if "attrs" in record:
            output_data[path]["attrs"] = record["attrs"]

    output_p = Path(output_path)
    output_p.parent.mkdir(parents=True, exist_ok=True)
    with open(output_p, "w", encoding="utf-8") as f:
        json.dump(output_data, f, ensure_ascii=False, indent=2)

    return {"converted": len(records), "output_file": str(output_p)}


def hdf5_to_alpaca(
    input_path: str,
    output_path: str,
) -> Dict[str, Any]:
    """Convert HDF5 datasets to Alpaca format.

    Args:
        input_path: path to HDF5 file
        output_path: path to output Alpaca JSON file

    Returns:
        dictionary with conversion statistics
    """
    reader = HDF5Reader(input_path)
    records = reader.read_all()

    alpaca_records = []
    for record in records:
        shape = record.get("shape", [])
        dtype = record.get("dtype", "")

        alpaca_records.append({
            "instruction": f"Process HDF5 dataset '{record['path']}':",
            "input": f"shape={shape}, dtype={dtype}",
            "output": json.dumps(record.get("data", [])),
        })

    output_p = Path(output_path)
    output_p.parent.mkdir(parents=True, exist_ok=True)
    with open(output_p, "w", encoding="utf-8") as f:
        json.dump(alpaca_records, f, ensure_ascii=False, indent=2)

    return {"converted": len(alpaca_records), "output_file": str(output_p)}
