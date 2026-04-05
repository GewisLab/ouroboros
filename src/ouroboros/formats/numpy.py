"""
NumPy format adapter for Ouroboros.

Provides read/write support for NumPy .npy and .npz files.
Useful for handling numerical arrays and embeddings.
"""

import json
from typing import Dict, Any, List, Iterator, Optional, Union
from pathlib import Path

from ouroboros.core.adapter import ReaderBase, WriterBase


class NumpyReader(ReaderBase):
    """Reader for NumPy .npy and .npz files.

    Supports reading numpy arrays and handling embeddings.
    """

    def __init__(
        self,
        path: str,
        key: Optional[str] = None,
        mmap_mode: Optional[str] = None,
    ):
        """Initialize the NumPy reader.

        Args:
            path: path to the NumPy file (.npy or .npz)
            key: for .npz files, the key to access (None = first key or 'arr_0')
            mmap_mode: memory mapping mode (None, 'r', 'r+', 'w+', 'c')
        """
        super().__init__()
        self.path = Path(path)
        self.key = key
        self.mmap_mode = mmap_mode

    def read_stream(self) -> Iterator[Dict[str, Any]]:
        """Stream numpy array records.

        Yields:
            Dictionary with 'id', 'array' and metadata
        """
        try:
            import numpy as np
        except ImportError:
            raise ImportError("numpy is required for NumPy format support")

        path = self.path

        if path.suffix == ".npz":
            with np.load(path, mmap_mode=self.mmap_mode) as data:
                if self.key:
                    keys = [self.key] if self.key in data.files else []
                else:
                    keys = data.files

                for i, key in enumerate(keys):
                    array = data[key]
                    yield {
                        "id": key,
                        "array": array,
                        "shape": array.shape,
                        "dtype": str(array.dtype),
                        "key": key,
                    }
        else:
            array = np.load(path, mmap_mode=self.mmap_mode)
            yield {
                "id": path.stem,
                "array": array,
                "shape": array.shape,
                "dtype": str(array.dtype),
                "file": str(path),
            }

    def read_all(self) -> List[Dict[str, Any]]:
        """Read all numpy arrays.

        Returns:
            List of all array records
        """
        return list(self.read_stream())


class NumpyWriter(WriterBase):
    """Writer for NumPy .npy and .npz files."""

    def __init__(
        self,
        path: str,
        compressed: bool = False,
    ):
        """Initialize the NumPy writer.

        Args:
            path: path to output file (.npy or .npz)
            compressed: for .npz, whether to use compression
        """
        super().__init__()
        self.path = Path(path)
        self.compressed = compressed
        self._arrays: Dict[str, Any] = {}
        self._record_count = 0

    def write_stream(self, records: List[Dict[str, Any]]) -> None:
        """Write numpy array records.

        Args:
            records: list of records with 'array' field
        """
        try:
            import numpy as np
        except ImportError:
            raise ImportError("numpy is required for NumPy format support")

        for record in records:
            array = record.get("array")
            if array is None:
                continue

            if not isinstance(array, np.ndarray):
                array = np.array(array)

            key = record.get("key", f"arr_{self._record_count}")
            self._arrays[key] = array
            self._record_count += 1

    def __enter__(self):
        """Context manager entry."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        if exc_type is None and self._arrays:
            import numpy as np

            if len(self._arrays) == 1:
                array = list(self._arrays.values())[0]
                np.save(self.path, array)
            else:
                if self.compressed:
                    np.savez_compressed(self.path, **self._arrays)
                else:
                    np.savez(self.path, **self._arrays)

        return False


def numpy_to_alpaca(
    input_path: str,
    output_path: str,
    flatten: bool = False,
) -> Dict[str, Any]:
    """Convert numpy embeddings to Alpaca format.

    Args:
        input_path: path to numpy file
        output_path: path to output Alpaca JSON file
        flatten: whether to flatten the array to 1D

    Returns:
        dictionary with conversion statistics
    """
    try:
        import numpy as np
    except ImportError:
        raise ImportError("numpy is required")

    reader = NumpyReader(input_path)
    records = reader.read_all()

    alpaca_records = []
    for record in records:
        array = record["array"]
        if flatten and array.ndim > 1:
            array = array.flatten()

        alpaca_records.append({
            "instruction": "Process this embedding vector:",
            "input": f"shape={array.shape}, dtype={array.dtype}",
            "output": json.dumps(array.tolist()),
        })

    output_p = Path(output_path)
    output_p.parent.mkdir(parents=True, exist_ok=True)
    with open(output_p, "w", encoding="utf-8") as f:
        json.dump(alpaca_records, f, ensure_ascii=False, indent=2)

    return {"converted": len(alpaca_records), "output_file": str(output_p)}


def numpy_to_json(
    input_path: str,
    output_path: str,
    orient: str = "records",
) -> Dict[str, Any]:
    """Convert numpy array to JSON.

    Args:
        input_path: path to numpy file
        output_path: path to output JSON file
        orient: JSON orientation ('records', 'list', etc.)

    Returns:
        dictionary with conversion statistics
    """
    try:
        import numpy as np
    except ImportError:
        raise ImportError("numpy is required")

    reader = NumpyReader(input_path)
    records = reader.read_all()

    if len(records) == 1:
        data = records[0]["array"]
        if orient == "records":
            data = data.tolist() if isinstance(data, np.ndarray) else list(data)
        elif orient == "list":
            data = data.tolist() if isinstance(data, np.ndarray) else [list(data)]
    else:
        data = {}
        for record in records:
            key = record["key"]
            arr = record["array"]
            data[key] = arr.tolist() if isinstance(arr, np.ndarray) else list(arr)

    output_p = Path(output_path)
    output_p.parent.mkdir(parents=True, exist_ok=True)
    with open(output_p, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    return {"converted": len(records), "output_file": str(output_p)}
