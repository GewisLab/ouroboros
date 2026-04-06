"""
Parquet-based caching for dataset transformations.

Provides efficient caching with Arrow IPC format:
- Zero-copy reads with memory mapping
- Column-wise storage for efficient filtering
- Schema evolution support
"""

import json
import hashlib
from pathlib import Path
from typing import Dict, Any, List, Optional, Union, Iterator, Callable
from dataclasses import dataclass
from datetime import datetime
import threading


def _check_pyarrow():
    """Check if pyarrow is available."""
    try:
        import pyarrow as pa
        return pa
    except ImportError:
        raise ImportError(
            "PyArrow is required for Parquet caching. "
            "Install with: pip install pyarrow"
        )


def _check_polars():
    """Check if polars is available."""
    try:
        import polars as pl
        return pl
    except ImportError:
        return None


@dataclass
class CacheEntry:
    """Cache entry metadata."""
    original_path: str
    cached_path: str
    checksum: str
    created_at: str
    record_count: int
    size_bytes: int
    schema: Dict[str, str]


class ParquetCache:
    """Parquet-based cache manager.

    Caches dataset transformations to Parquet for fast reuse.

    Usage:
        cache = ParquetCache("./cache")
        cached = cache.get("input.json", "transformation_v1")
        if cached:
            df = cached.to_dataframe()
        else:
            df = transform_data("input.json")
            cache.put("input.json", "transformation_v1", df)
    """

    def __init__(
        self,
        cache_dir: str = ".ouroboros_cache",
        max_size_gb: float = 10.0,
        compression: str = "zstd",
    ):
        """Initialize Parquet cache.

        Args:
            cache_dir: Directory for cache files
            max_size_gb: Maximum cache size in GB
            compression: Compression algorithm (zstd, snappy, gzip)
        """
        self._pa = _check_pyarrow()
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.max_size_bytes = int(max_size_gb * 1024 ** 3)
        self.compression = compression
        self._index_file = self.cache_dir / "cache_index.json"
        self._lock = threading.Lock()
        self._load_index()

    def _load_index(self) -> None:
        """Load cache index from disk."""
        if self._index_file.exists():
            with open(self._index_file, 'r', encoding='utf-8') as f:
                self._index: Dict[str, CacheEntry] = {}
                data = json.load(f)
                for key, value in data.items():
                    self._index[key] = CacheEntry(**value)
        else:
            self._index = {}

    def _save_index(self) -> None:
        """Save cache index to disk."""
        data = {
            key: {
                'original_path': entry.original_path,
                'cached_path': entry.cached_path,
                'checksum': entry.checksum,
                'created_at': entry.created_at,
                'record_count': entry.record_count,
                'size_bytes': entry.size_bytes,
                'schema': entry.schema,
            }
            for key, entry in self._index.items()
        }
        with open(self._index_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2)

    def _compute_checksum(self, path: Path) -> str:
        """Compute SHA256 checksum of a file."""
        sha256 = hashlib.sha256()
        with open(path, 'rb') as f:
            for chunk in iter(lambda: f.read(8192), b''):
                sha256.update(chunk)
        return sha256.hexdigest()

    def _compute_data_checksum(self, data: Any) -> str:
        """Compute checksum of in-memory data."""
        if hasattr(data, 'to_arrow'):
            data = data.to_arrow()
        if hasattr(data, 'to_bytes'):
            data = data.to_bytes()
        return hashlib.sha256(str(data).encode()).hexdigest()

    def _make_cache_key(self, source_path: str, transformation: str) -> str:
        """Create a unique cache key."""
        source_checksum = self._compute_checksum(Path(source_path))
        key_str = f"{source_path}:{source_checksum}:{transformation}"
        return hashlib.sha256(key_str.encode()).hexdigest()

    def get_cache_path(self, cache_key: str) -> Path:
        """Get the cache file path for a key."""
        return self.cache_dir / f"{cache_key}.parquet"

    def get(
        self,
        source_path: str,
        transformation: str,
    ) -> Optional['pa.ipc.RecordBatchReader']:
        """Get cached data if available.

        Args:
            source_path: Original data source path
            transformation: Transformation identifier

        Returns:
            RecordBatchReader if cached, None otherwise
        """
        cache_key = self._make_cache_key(source_path, transformation)
        cache_path = self.get_cache_path(cache_key)

        if not cache_path.exists():
            return None

        entry = self._index.get(cache_key)
        if not entry:
            return None

        source_checksum = self._compute_checksum(Path(source_path))
        if entry.checksum != source_checksum:
            del self._index[cache_key]
            self._save_index()
            return None

        try:
            reader = pa.ipc.open_file(str(cache_path))
            return reader
        except Exception:
            return None

    def put(
        self,
        source_path: str,
        transformation: str,
        data: Any,
        schema: Optional[Dict[str, str]] = None,
    ) -> str:
        """Store data in cache.

        Args:
            source_path: Original data source path
            transformation: Transformation identifier
            data: Data to cache (Polars DataFrame, PyArrow Table, or list of dicts)
            schema: Optional schema info

        Returns:
            Cache key
        """
        cache_key = self._make_cache_key(source_path, transformation)
        cache_path = self.get_cache_path(cache_key)

        self._ensure_cache_space(len(data) if hasattr(data, '__len__') else 1000)

        if hasattr(data, 'to_arrow'):
            table = data.to_arrow()
        elif isinstance(data, pa.Table):
            table = data
        elif isinstance(data, list):
            table = pa.Table.from_pylist(data)
        else:
            raise ValueError(f"Unsupported data type: {type(data)}")

        with pa.OSFile(str(cache_path), 'wb') as f:
            writer = pa.ipc.new_file(f, table.schema)
            for batch in table.to_batches():
                writer.write_batch(batch)
            writer.close()

        file_size = cache_path.stat().st_size
        source_checksum = self._compute_checksum(Path(source_path))

        entry = CacheEntry(
            original_path=source_path,
            cached_path=str(cache_path),
            checksum=source_checksum,
            created_at=datetime.now().isoformat(),
            record_count=len(table),
            size_bytes=file_size,
            schema=schema or {},
        )

        with self._lock:
            self._index[cache_key] = entry
            self._save_index()

        return cache_key

    def _ensure_cache_space(self, num_records: int) -> None:
        """Ensure there's enough space in the cache."""
        current_size = sum(e.size_bytes for e in self._index.values())

        while current_size > self.max_size_bytes and self._index:
            oldest_key = min(
                self._index.keys(),
                key=lambda k: self._index[k].created_at
            )
            cache_path = Path(self._index[oldest_key].cached_path)
            if cache_path.exists():
                cache_path.unlink()
            del self._index[oldest_key]
            current_size = sum(e.size_bytes for e in self._index.values())

        self._save_index()

    def clear(self) -> None:
        """Clear all cache entries."""
        for entry in self._index.values():
            cache_path = Path(entry.cached_path)
            if cache_path.exists():
                cache_path.unlink()

        self._index = {}
        self._save_index()

    def invalidate(self, source_path: str) -> None:
        """Invalidate all cache entries for a source path.

        Args:
            source_path: Source path to invalidate
        """
        keys_to_delete = [
            key for key, entry in self._index.items()
            if entry.original_path == source_path
        ]

        for key in keys_to_delete:
            cache_path = Path(self._index[key].cached_path)
            if cache_path.exists():
                cache_path.unlink()
            del self._index[key]

        self._save_index()

    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics.

        Returns:
            Dictionary with cache stats
        """
        total_size = sum(e.size_bytes for e in self._index.values())
        total_records = sum(e.record_count for e in self._index.values())

        return {
            'num_entries': len(self._index),
            'total_size_bytes': total_size,
            'total_size_gb': total_size / (1024 ** 3),
            'total_records': total_records,
            'max_size_gb': self.max_size_bytes / (1024 ** 3),
        }


def read_as_parquet(
    path: Union[str, Path],
    cache: Optional[ParquetCache] = None,
) -> 'pa.Table':
    """Read data file as PyArrow Table with optional caching.

    Args:
        path: Path to data file
        cache: Optional ParquetCache instance

    Returns:
        PyArrow Table
    """
    path = Path(path)
    pa = _check_pyarrow()

    if cache:
        cached = cache.get(str(path), "read")
        if cached:
            return cached.read_all()

    if path.suffix == ".parquet":
        return pa.parquet.read_table(str(path))
    elif path.suffix == ".json":
        with open(path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return pa.Table.from_pylist(data)
    elif path.suffix == ".jsonl":
        data = []
        with open(path, 'r', encoding='utf-8') as f:
            for line in f:
                if line.strip():
                    data.append(json.loads(line))
        return pa.Table.from_pylist(data)
    else:
        raise ValueError(f"Unsupported file format: {path.suffix}")


def write_as_parquet(
    data: Any,
    path: Union[str, Path],
    cache: Optional[ParquetCache] = None,
    compression: str = "zstd",
) -> None:
    """Write data to Parquet file.

    Args:
        data: Data to write (Polars DF, PyArrow Table, or list of dicts)
        path: Output path
        cache: Optional ParquetCache instance
        compression: Compression algorithm
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    pa = _check_pyarrow()

    if hasattr(data, 'to_arrow'):
        table = data.to_arrow()
    elif isinstance(data, list):
        table = pa.Table.from_pylist(data)
    else:
        table = data

    pa.parquet.write_table(table, str(path), compression=compression)

    if cache:
        cache.put(str(path), "write", table)
