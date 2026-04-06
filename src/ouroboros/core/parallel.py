"""
Parallel processing utilities for Ouroboros.

Provides multi-process and multi-threaded processing capabilities.
"""

import os
import threading
import queue
import multiprocessing as mp
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor, as_completed
from typing import Callable, Iterable, Iterator, List, Any, Optional, TypeVar, Dict, Tuple
from functools import partial


T = TypeVar("T")
R = TypeVar("R")


class ExecutorPool:
    """进程池复用器 - 避免重复创建销毁进程池的开销"""

    _pools: Dict[Tuple[int, bool], ProcessPoolExecutor] = {}
    _lock = threading.Lock()

    @classmethod
    def get_pool(cls, num_workers: int, use_threads: bool = False) -> ProcessPoolExecutor:
        """获取或创建进程池

        Args:
            num_workers: worker 数量
            use_threads: 是否使用线程（不建议，保留兼容性）

        Returns:
            ProcessPoolExecutor 实例
        """
        key = (num_workers, use_threads)
        with cls._lock:
            if key not in cls._pools:
                cls._pools[key] = ProcessPoolExecutor(max_workers=num_workers)
            return cls._pools[key]

    @classmethod
    def shutdown_all(cls) -> None:
        """关闭所有进程池"""
        with cls._lock:
            for pool in cls._pools.values():
                pool.shutdown(wait=False)
            cls._pools.clear()


def get_default_workers() -> int:
    """Get default number of workers based on CPU count.

    Returns:
        recommended number of workers
    """
    cpu_count = os.cpu_count() or 1
    return max(1, cpu_count - 1)


def chunk_map(
    func: Callable[[List[T]], List[R]],
    iterable: Iterable[T],
    num_workers: Optional[int] = None,
    chunk_size: int = 100,
) -> Iterator[List[R]]:
    """Chunk 级别的并行处理 - 减少 IPC 次数

    与 parallel_map 的区别：
    - parallel_map: 每条记录一次 IPC（高开销）
    - chunk_map: 每个 chunk 一次 IPC（低开销）

    Args:
        func: 处理一个 chunk 的函数，输入和输出都是 List
        iterable: 数据迭代器
        num_workers: worker 数量
        chunk_size: 每个 chunk 的大小

    Yields:
        处理后的 chunk 结果列表

    Example:
        def process_batch(batch):
            return [transform(x) for x in batch]

        for result_chunk in chunk_map(process_batch, records, chunk_size=100):
            writer.write_batch(result_chunk)
    """
    if num_workers is None:
        num_workers = get_default_workers()

    if num_workers == 1:
        for chunk in _chunk_iterable(iterable, chunk_size):
            yield func(chunk)
        return

    executor = ExecutorPool.get_pool(num_workers, use_threads=False)

    chunks = list(_chunk_iterable(iterable, chunk_size))
    if not chunks:
        return

    futures = []
    for chunk in chunks:
        future = executor.submit(func, chunk)
        futures.append(future)

    for future in futures:
        yield future.result()


def parallel_map(
    func: Callable[[T], R],
    iterable: Iterable[T],
    num_workers: Optional[int] = None,
    chunk_size: int = 1,
    use_threads: bool = False,
) -> Iterator[R]:
    """Apply function to items in parallel.

    Args:
        func: function to apply to each item
        iterable: items to process
        num_workers: number of worker processes/threads
        chunk_size: number of items per chunk (for ProcessPoolExecutor)
        use_threads: use threads instead of processes (not recommended, subject to GIL)

    Yields:
        results from the function

    Note:
        For better performance, consider using chunk_map() which processes
        items in batches to reduce IPC overhead.
    """
    if num_workers is None:
        num_workers = get_default_workers()

    if num_workers == 1:
        for item in iterable:
            yield func(item)
        return

    if chunk_size > 1 and not use_threads:
        executor = ExecutorPool.get_pool(num_workers, use_threads=False)
        for chunk in _chunk_iterable(iterable, chunk_size):
            results = executor.submit(lambda c: [func(x) for x in c], chunk)
            for r in results.result():
                yield r
    else:
        executor_class = ThreadPoolExecutor if use_threads else ProcessPoolExecutor
        with executor_class(max_workers=num_workers) as executor:
            futures = [executor.submit(func, item) for item in iterable]
            for future in as_completed(futures):
                yield future.result()


def _chunk_iterable(iterable: Iterable[T], chunk_size: int) -> Iterator[List[T]]:
    """Split iterable into chunks.

    Args:
        iterable: items to chunk
        chunk_size: size of each chunk

    Yields:
        chunks of items
    """
    chunk = []
    for item in iterable:
        chunk.append(item)
        if len(chunk) >= chunk_size:
            yield chunk
            chunk = []
    if chunk:
        yield chunk


def parallel_map_class(
    cls: type,
    func_name: str,
    items: List[Any],
    num_workers: Optional[int] = None,
) -> List[Any]:
    """Apply class method to items in parallel using multiprocessing.

    This is useful when the function requires pickling the class instance.

    Args:
        cls: class with the method to call
        func_name: name of the method to call
        items: items to process
        num_workers: number of worker processes

    Returns:
        list of results
    """
    if num_workers is None:
        num_workers = get_default_workers()

    def _apply_method(item):
        instance = cls()
        method = getattr(instance, func_name)
        return method(item)

    with ProcessPoolExecutor(max_workers=num_workers) as executor:
        return list(executor.map(_apply_method, items))


def thread_map(
    func: Callable[[T], R],
    iterable: Iterable[T],
    max_workers: Optional[int] = None,
) -> Iterator[R]:
    """Apply function to items using thread pool.

    Args:
        func: function to apply to each item
        iterable: items to process
        max_workers: maximum number of threads

    Yields:
        results from the function
    """
    if max_workers is None:
        max_workers = get_default_workers()

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        for item in iterable:
            yield executor.submit(func, item)


def process_map(
    func: Callable[[T], R],
    iterable: Iterable[T],
    max_workers: Optional[int] = None,
    chunksize: int = 1,
) -> Iterator[R]:
    """Apply function to items using process pool.

    Args:
        func: function to apply to each item
        iterable: items to process
        max_workers: maximum number of processes
        chunksize: chunksize for imap

    Yields:
        results from the function
    """
    if max_workers is None:
        max_workers = get_default_workers()

    with ProcessPoolExecutor(max_workers=max_workers) as executor:
        yield from executor.map(func, iterable, chunksize=chunksize)


class BatchProcessor:
    """Process items in batches for efficiency.

    Useful when processing individual items has high overhead.
    """

    def __init__(
        self,
        batch_size: int = 32,
        num_workers: Optional[int] = None,
        use_threads: bool = False,
    ):
        """Initialize batch processor.

        Args:
            batch_size: number of items per batch
            num_workers: number of parallel workers
            use_threads: use threads instead of processes
        """
        self.batch_size = batch_size
        self.num_workers = num_workers or get_default_workers()
        self.use_threads = use_threads

    def process(
        self,
        items: Iterable[T],
        process_func: Callable[[List[T]], List[R]],
    ) -> Iterator[R]:
        """Process items in batches.

        Args:
            items: items to process
            process_func: function that processes a batch

        Yields:
            individual results from processing
        """
        batch = []
        for item in items:
            batch.append(item)
            if len(batch) >= self.batch_size:
                results = process_func(batch)
                yield from results
                batch = []

        if batch:
            results = process_func(batch)
            yield from results

    def process_parallel(
        self,
        items: Iterable[T],
        process_func: Callable[[T], R],
    ) -> Iterator[R]:
        """Process items in batches using parallel workers.

        Args:
            items: items to process
            process_func: function to apply to each item

        Yields:
            results from processing
        """
        executor_class = ThreadPoolExecutor if self.use_threads else ProcessPoolExecutor

        batch = []
        with executor_class(max_workers=self.num_workers) as executor:
            futures = []

            for item in items:
                batch.append(item)
                if len(batch) >= self.batch_size:
                    futures.append(executor.submit(self._process_batch, process_func, batch))
                    batch = []

            if batch:
                futures.append(executor.submit(self._process_batch, process_func, batch))

            for future in as_completed(futures):
                yield from future.result()

    @staticmethod
    def _process_batch(func: Callable[[T], R], batch: List[T]) -> List[R]:
        """Process a batch of items.

        Args:
            func: function to apply
            batch: items to process

        Returns:
            results
        """
        return [func(item) for item in batch]


def map_reduce(
    map_func: Callable[[T], Any],
    reduce_func: Callable[[Any, Any], Any],
    items: Iterable[T],
    num_workers: Optional[int] = None,
) -> Any:
    """Map-reduce pattern implementation.

    Args:
        map_func: function to apply to each item (map step)
        reduce_func: function to combine results (reduce step)
        items: items to process
        num_workers: number of parallel workers

    Returns:
        final reduced result
    """
    results = list(parallel_map(map_func, items, num_workers=num_workers))

    if not results:
        return None

    result = results[0]
    for r in results[1:]:
        result = reduce_func(result, r)

    return result


class ParallelIterator:
    """Iterator that processes items in parallel.

    Provides lazy evaluation with parallel processing.
    """

    def __init__(
        self,
        iterable: Iterable[T],
        func: Callable[[T], R],
        num_workers: Optional[int] = None,
        chunk_size: int = 1,
    ):
        """Initialize parallel iterator.

        Args:
            iterable: items to process
            func: function to apply
            num_workers: number of parallel workers
            chunk_size: items per chunk
        """
        self.iterable = iterable
        self.func = func
        self.num_workers = num_workers or get_default_workers()
        self.chunk_size = chunk_size

    def __iter__(self) -> Iterator[R]:
        """Iterate with parallel processing."""
        return parallel_map(
            self.func,
            self.iterable,
            num_workers=self.num_workers,
            chunk_size=self.chunk_size,
        )

    def __len__(self) -> Optional[int]:
        """Get length if available."""
        if hasattr(self.iterable, "__len__"):
            return len(self.iterable)
        return None
