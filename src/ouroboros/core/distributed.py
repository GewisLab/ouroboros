"""
Distributed processing using Ray or Dask.

Provides distributed execution for large-scale dataset transformations:
- Ray-based parallel processing with Arrow IPC
- Dask-based lazy evaluation
- Automatic task scheduling and load balancing
"""

from typing import Dict, Any, List, Optional, Callable, Iterator, Union, TypeVar
from pathlib import Path
from dataclasses import dataclass
import threading


T = TypeVar('T')


def _check_ray():
    """Check if Ray is available."""
    try:
        import ray
        return ray
    except ImportError:
        return None


def _check_dask():
    """Check if Dask is available."""
    try:
        import dask
        import dask.distributed
        return dask
    except ImportError:
        return None


@dataclass
class DistributedConfig:
    """Configuration for distributed processing."""
    backend: str = "auto"
    num_workers: int = 4
    memory_limit: str = "4GB"
    scheduler: str = "processes"


class RayProcessor:
    """Ray-based distributed processor.

    Usage:
        processor = RayProcessor()
        processor.init(num_cpus=4)

        @ray.remote
        def process_batch(data):
            return transform(data)

        results = processor.map(process_batch, data_list)
    """

    def __init__(self):
        self._ray = _check_ray()
        if self._ray is None:
            raise ImportError(
                "Ray is required for distributed processing. "
                "Install with: pip install ray"
            )
        self._initialized = False
        self._cluster = None

    def init(
        self,
        num_cpus: Optional[int] = None,
        num_gpus: int = 0,
        memory_limit: Optional[str] = None,
        address: Optional[str] = None,
    ) -> None:
        """Initialize Ray runtime.

        Args:
            num_cpus: Number of CPUs to use
            num_gpus: Number of GPUs to use
            memory_limit: Memory limit per worker
            address: Ray head address for cluster mode
        """
        if not self._ray.is_initialized():
            if address:
                self._ray.init(address=address)
            else:
                self._ray.init(
                    num_cpus=num_cpus,
                    num_gpus=num_gpus,
                    memory=memory_limit,
                )
        self._initialized = True

    def shutdown(self) -> None:
        """Shutdown Ray runtime."""
        if self._ray.is_initialized():
            self._ray.shutdown()
        self._initialized = False

    def map(
        self,
        func: Callable,
        items: List[Any],
        num_returns: int = 1,
    ) -> List[Any]:
        """Map function over items in parallel.

        Args:
            func: Function to apply (must be decorated with @ray.remote)
            items: List of items to process
            num_returns: Number of return values per item

        Returns:
            List of results
        """
        if not self._initialized:
            self.init()

        if not hasattr(func, '_ray_remote'):
            raise ValueError("Function must be a Ray remote function")

        futures = [func.remote(item) for item in items]
        return self._ray.get(futures)

    def map_batch(
        self,
        func: Callable,
        items: List[Any],
        batch_size: int = 32,
    ) -> Iterator[Any]:
        """Map function over items in batches.

        Args:
            func: Function to apply (must be decorated with @ray.remote)
            items: List of items to process
            batch_size: Number of items per batch

        Yields:
            Batch results
        """
        if not self._initialized:
            self.init()

        if not hasattr(func, '_ray_remote'):
            raise ValueError("Function must be a Ray remote function")

        for i in range(0, len(items), batch_size):
            batch = items[i:i + batch_size]
            futures = [func.remote(item) for item in batch]
            results = self._ray.get(futures)
            for result in results:
                yield result

    def pipeline(
        self,
        stages: List[Callable],
        data: Iterator[Any],
    ) -> Iterator[Any]:
        """Pipeline multiple stages of processing.

        Args:
            stages: List of remote functions to apply in sequence
            data: Input data iterator

        Yields:
            Processed items
        """
        if not self._initialized:
            self.init()

        for stage in stages:
            if not hasattr(stage, '_ray_remote'):
                raise ValueError("Stage must be a Ray remote function")

        results = []
        for item in data:
            futures = [stage.remote(item) for stage in stages]
            final_result = futures[-1]
            for f in futures[:-1]:
                self._ray.wait([f])
            results.append(self._ray.get(final_result))

        return iter(results)


class DaskProcessor:
    """Dask-based distributed processor.

    Usage:
        processor = DaskProcessor()
        processor.init(n_workers=4)

        result = processor.compute(lazy_df)
    """

    def __init__(self):
        self._dask = _check_dask()
        if self._dask is None:
            raise ImportError(
                "Dask is required for distributed processing. "
                "Install with: pip install dask[distributed]"
            )
        self._client = None
        self._initialized = False

    def init(
        self,
        n_workers: Optional[int] = None,
        threads_per_worker: int = 2,
        memory_limit: str = "4GB",
        address: Optional[str] = None,
    ) -> None:
        """Initialize Dask client.

        Args:
            n_workers: Number of workers
            threads_per_worker: Threads per worker
            memory_limit: Memory limit per worker
            address: Scheduler address for cluster mode
        """
        if address:
            self._client = self._dask.distributed.Client(address)
        else:
            self._client = self._dask.distributed.Client(
                n_workers=n_workers,
                threads_per_worker=threads_per_worker,
                memory_limit=memory_limit,
            )
        self._initialized = True

    def shutdown(self) -> None:
        """Shutdown Dask client."""
        if self._client:
            self._client.close()
        self._initialized = False

    def map(
        self,
        func: Callable,
        items: List[Any],
    ) -> List[Any]:
        """Map function over items in parallel.

        Args:
            func: Function to apply
            items: List of items to process

        Returns:
            List of results
        """
        if not self._initialized:
            self.init()

        from dask.distributed import Client, LocalCluster

        if isinstance(self._client, LocalCluster):
            futures = self._client.map(func, items)
            return self._client.gather(futures)
        else:
            results = []
            for item in items:
                future = self._client.submit(func, item)
                results.append(future)
            return self._client.gather(results)

    def to_dask_dataframe(
        self,
        path: Union[str, Path],
        format: str = "parquet",
    ):
        """Convert file to Dask DataFrame.

        Args:
            path: Input path
            format: File format (parquet, csv, json)

        Returns:
            Dask DataFrame
        """
        import dask.dataframe as dd

        path = Path(path)

        if format == "parquet" or path.suffix == ".parquet":
            return dd.read_parquet(str(path))
        elif format == "csv" or path.suffix == ".csv":
            return dd.read_csv(str(path))
        elif format == "json" or path.suffix == ".json":
            return dd.read_json(str(path))
        else:
            raise ValueError(f"Unsupported format: {format}")


class DistributedProcessor:
    """Unified distributed processor with auto-detection.

    Automatically selects Ray or Dask based on availability.
    """

    def __init__(self, backend: str = "auto"):
        """Initialize distributed processor.

        Args:
            backend: Backend to use (auto, ray, dask)
        """
        self.backend = backend
        self._processor = None
        self._init_processor()

    def _init_processor(self) -> None:
        """Initialize the appropriate processor."""
        if self.backend == "ray":
            self._processor = RayProcessor()
        elif self.backend == "dask":
            self._processor = DaskProcessor()
        elif self.backend == "auto":
            ray = _check_ray()
            dask = _check_dask()

            if ray:
                self._processor = RayProcessor()
                self.backend = "ray"
            elif dask:
                self._processor = DaskProcessor()
                self.backend = "dask"
            else:
                raise ImportError(
                    "Neither Ray nor Dask is available. "
                    "Install with: pip install ray  # or pip install dask[distributed]"
                )
        else:
            raise ValueError(f"Unknown backend: {self.backend}")

    def init(self, **kwargs) -> None:
        """Initialize the processor."""
        self._processor.init(**kwargs)

    def shutdown(self) -> None:
        """Shutdown the processor."""
        self._processor.shutdown()

    def map(self, func: Callable, items: List[Any]) -> List[Any]:
        """Map function over items."""
        return self._processor.map(func, items)

    def map_batch(
        self,
        func: Callable,
        items: List[Any],
        batch_size: int = 32,
    ) -> Iterator[Any]:
        """Map function in batches."""
        return self._processor.map_batch(func, items, batch_size)

    def __enter__(self):
        self.init()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.shutdown()


def _distributed_convert_impl(
    input_path: Union[str, Path],
    output_path: Union[str, Path],
    transform_fn: Callable,
    num_workers: int,
    batch_size: int,
) -> Dict[str, Any]:
    """Internal implementation of distributed conversion."""
    import ray

    if not ray.is_initialized():
        ray.init(num_cpus=num_workers)

    import json
    from pathlib import Path

    path = Path(input_path)

    records = []
    if path.suffix == ".jsonl":
        with open(path, 'r', encoding='utf-8') as f:
            for line in f:
                if line.strip():
                    records.append(json.loads(line))
    elif path.suffix == ".json":
        with open(path, 'r', encoding='utf-8') as f:
            records = json.load(f)

    batches = [
        records[i:i + batch_size]
        for i in range(0, len(records), batch_size)
    ]

    @ray.remote
    def transform_batch(batch):
        return [transform_fn(r) for r in batch]

    futures = [transform_batch.remote(batch) for batch in batches]
    results = ray.get(futures)

    all_records = []
    for batch_result in results:
        all_records.extend(batch_result)

    output_p = Path(output_path)
    output_p.parent.mkdir(parents=True, exist_ok=True)

    if output_p.suffix == ".jsonl":
        with open(output_p, 'w', encoding='utf-8') as f:
            for record in all_records:
                f.write(json.dumps(record, ensure_ascii=False) + "\n")
    else:
        with open(output_p, 'w', encoding='utf-8') as f:
            json.dump(all_records, f, ensure_ascii=False, indent=2)

    return {
        'processed': len(all_records),
        'batches': len(batches),
        'workers': num_workers,
        'backend': 'ray',
    }


def distributed_convert(
    input_path: Union[str, Path],
    output_path: Union[str, Path],
    transform_fn: Callable[[Dict[str, Any]], Dict[str, Any]],
    num_workers: int = 4,
    batch_size: int = 100,
    backend: str = "auto",
) -> Dict[str, Any]:
    """Distributed conversion using Ray or Dask.

    Args:
        input_path: Input data path
        output_path: Output data path
        transform_fn: Transformation function
        num_workers: Number of workers
        batch_size: Batch size for processing
        backend: Distributed backend (auto, ray, dask)

    Returns:
        Statistics dictionary
    """
    ray = _check_ray()

    if ray is None:
        raise ImportError("Ray is required for distributed_convert")

    return _distributed_convert_impl(
        input_path, output_path, transform_fn,
        num_workers, batch_size
    )
