"""StreamManager 流式处理核心

提供流式处理、批量处理和并行处理能力。
"""

from typing import Iterator, List, Callable, Optional, Any, Union, TypeVar, Generic
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor, as_completed
from functools import partial
import multiprocessing as mp

from ouroboros.core.exceptions import StreamError


T = TypeVar("T")
R = TypeVar("R")


class StreamManager:
    """流式处理管理器

    提供流式数据处理、批量处理和并行处理能力。
    支持多进程和多线程两种并行模式。
    """

    def __init__(
        self,
        batch_size: int = 32,
        num_workers: int = 1,
        use_threads: bool = False,
        chunk_size: int = 1000,
    ):
        """初始化流式处理管理器

        Args:
            batch_size: 批量大小，用于批处理模式
            num_workers: 并行工作进程/线程数，1 表示串行处理
            use_threads: True 使用线程，False 使用进程
            chunk_size: 大数据块分割大小
        """
        if batch_size <= 0:
            raise StreamError(f"batch_size 必须大于 0，实际为 {batch_size}")
        if num_workers < 1:
            raise StreamError(f"num_workers 必须 >= 1，实际为 {num_workers}")
        if chunk_size <= 0:
            raise StreamError(f"chunk_size 必须大于 0，实际为 {chunk_size}")

        self.batch_size = batch_size
        self.num_workers = num_workers
        self.use_threads = use_threads
        self.chunk_size = chunk_size

    def process(
        self,
        data: Iterator[T],
        transform: Optional[Callable[[T], R]] = None,
    ) -> Iterator[R]:
        """流式处理数据

        Args:
            data: 数据迭代器
            transform: 可选的转换函数

        Yields:
            处理后的数据
        """
        if self.num_workers > 1:
            return self._parallel_process(data, transform)
        return self._sequential_process(data, transform)

    def _sequential_process(
        self,
        data: Iterator[T],
        transform: Optional[Callable[[T], R]] = None,
    ) -> Iterator[R]:
        """串行处理"""
        for item in data:
            if transform:
                yield transform(item)
            else:
                yield item

    def _parallel_process(
        self,
        data: Iterator[T],
        transform: Optional[Callable[[T], R]] = None,
    ) -> Iterator[R]:
        """并行处理"""
        if transform is None:
            transform = lambda x: x

        executor_class = ThreadPoolExecutor if self.use_threads else ProcessPoolExecutor

        with executor_class(max_workers=self.num_workers) as executor:
            futures = []
            for item in data:
                future = executor.submit(transform, item)
                futures.append(future)

                if len(futures) >= self.chunk_size:
                    for future in as_completed(futures):
                        yield future.result()
                    futures = []

            for future in as_completed(futures):
                yield future.result()

    def batch_process(
        self,
        data: Iterator[T],
        transform: Optional[Callable[[List[T]], List[R]]] = None,
    ) -> Iterator[List[R]]:
        """批量处理数据

        Args:
            data: 数据迭代器
            transform: 批量转换函数，输入批量数据，输出批量结果

        Yields:
            处理后的批量数据
        """
        if transform is None:
            transform = lambda batch: batch

        if self.num_workers > 1:
            return self._batch_parallel_process(data, transform)
        return self._batch_sequential_process(data, transform)

    def _batch_sequential_process(
        self,
        data: Iterator[T],
        transform: Callable[[List[T]], List[R]],
    ) -> Iterator[List[R]]:
        """批量串行处理"""
        batch = []
        for item in data:
            batch.append(item)
            if len(batch) >= self.batch_size:
                yield transform(batch)
                batch = []
        if batch:
            yield transform(batch)

    def _batch_parallel_process(
        self,
        data: Iterator[T],
        transform: Callable[[List[T]], List[R]],
    ) -> Iterator[List[R]]:
        """批量并行处理"""
        executor_class = ThreadPoolExecutor if self.use_threads else ProcessPoolExecutor

        batches = []
        for item in data:
            batches.append(item)
            if len(batches) >= self.batch_size:
                break

        while batches:
            if self.num_workers > 1:
                with executor_class(max_workers=self.num_workers) as executor:
                    chunk_batches = []
                    for i in range(0, len(batches), self.chunk_size):
                        chunk = batches[i : i + self.chunk_size]
                        future = executor.submit(transform, chunk)
                        chunk_batches.append(future)

                    for future in as_completed(chunk_batches):
                        yield future.result()
            else:
                yield transform(batches)

            batches = []
            for item in data:
                batches.append(item)
                if len(batches) >= self.batch_size:
                    break

        if batches:
            yield transform(batches)

    def map(
        self,
        data: Iterator[T],
        func: Callable[[T], R],
        **kwargs,
    ) -> Iterator[R]:
        """映射处理

        Args:
            data: 数据迭代器
            func: 映射函数
            **kwargs: 传递给 func 的额外参数

        Yields:
            处理后的数据
        """
        if kwargs:
            func = partial(func, **kwargs)

        for item in data:
            yield func(item)

    def filter(
        self,
        data: Iterator[T],
        predicate: Callable[[T], bool],
    ) -> Iterator[T]:
        """过滤处理

        Args:
            data: 数据迭代器
            predicate: 过滤谓词函数

        Yields:
            满足条件的数据
        """
        for item in data:
            if predicate(item):
                yield item

    def reduce(
        self,
        data: Iterator[T],
        func: Callable[[Any, T], Any],
        initial: Any = None,
    ) -> Any:
        """聚合处理

        Args:
            data: 数据迭代器
            func: 聚合函数
            initial: 初始值

        Returns:
            聚合结果
        """
        result = initial
        for item in data:
            if result is None:
                result = item
            else:
                result = func(result, item)
        return result

    def flat_map(
        self,
        data: Iterator[T],
        func: Callable[[T], Iterator[R]],
    ) -> Iterator[R]:
        """扁平映射处理

        Args:
            data: 数据迭代器
            func: 返回迭代器的映射函数

        Yields:
            扁平化后的数据
        """
        for item in data:
            for result in func(item):
                yield result

    def chunk(
        self,
        data: Iterator[T],
        size: Optional[int] = None,
    ) -> Iterator[List[T]]:
        """分块处理

        Args:
            data: 数据迭代器
            size: 块大小，默认使用 batch_size

        Yields:
            数据块列表
        """
        if size is None:
            size = self.batch_size

        chunk = []
        for item in data:
            chunk.append(item)
            if len(chunk) >= size:
                yield chunk
                chunk = []
        if chunk:
            yield chunk

    def tap(
        self,
        data: Iterator[T],
        func: Callable[[T], Any],
    ) -> Iterator[T]:
        """tap 处理（调试用）

        对每个元素执行副作用函数并返回原元素。

        Args:
            data: 数据迭代器
            func: 副作用函数

        Yields:
            原数据
        """
        for item in data:
            func(item)
            yield item

    def take(self, data: Iterator[T], n: int) -> Iterator[T]:
        """取前 n 个元素

        Args:
            data: 数据迭代器
            n: 要取的元素数量

        Yields:
            前 n 个元素
        """
        for i, item in enumerate(data):
            if i >= n:
                break
            yield item

    def take_while(self, data: Iterator[T], predicate: Callable[[T], bool]) -> Iterator[T]:
        """取满足条件的元素直到条件不满足

        Args:
            data: 数据迭代器
            predicate: 条件函数

        Yields:
            满足条件的元素
        """
        for item in data:
            if predicate(item):
                yield item
            else:
                break

    def drop(self, data: Iterator[T], n: int) -> Iterator[T]:
        """跳过前 n 个元素

        Args:
            data: 数据迭代器
            n: 要跳过的元素数量

        Yields:
            跳过后的元素
        """
        for i, item in enumerate(data):
            if i >= n:
                yield item

    def drop_while(self, data: Iterator[T], predicate: Callable[[T], bool]) -> Iterator[T]:
        """跳过满足条件的元素直到条件不满足

        Args:
            data: 数据迭代器
            predicate: 条件函数

        Yields:
            跳过后的元素
        """
        dropping = True
        for item in data:
            if dropping and predicate(item):
                continue
            dropping = False
            yield item

    def enumerate(self, data: Iterator[T], start: int = 0) -> Iterator[tuple]:
        """带索引迭代

        Args:
            data: 数据迭代器
            start: 起始索引

        Yields:
            (索引, 数据) 元组
        """
        for i, item in enumerate(data, start=start):
            yield i, item

    def zip(self, *iterators: Iterator) -> Iterator[tuple]:
        """合并多个迭代器

        Args:
            *iterators: 要合并的迭代器

        Yields:
            合并后的元组
        """
        import itertools

        for item in itertools.zip_longest(*iterators):
            yield item

    def tee(self, data: Iterator[T], n: int = 2) -> List[Iterator[T]]:
        """复制迭代器

        Args:
            data: 数据迭代器
            n: 复制份数

        Returns:
            迭代器列表
        """
        import itertools

        return list(itertools.tee(data, n))


class Pipeline:
    """数据处理管道

    将多个处理步骤组合成一个管道。
    """

    def __init__(self, *steps: Callable):
        """初始化管道

        Args:
            *steps: 处理步骤函数列表
        """
        self.steps = steps

    def __or__(self, other: Callable) -> "Pipeline":
        """管道组合操作符 |"""
        return Pipeline(*self.steps, other)

    def __ror__(self, data: Iterator) -> Iterator:
        """反向管道操作符 |"""
        return self.execute(data)

    def execute(self, data: Iterator) -> Iterator:
        """执行管道

        Args:
            data: 输入数据迭代器

        Returns:
            处理后的数据迭代器
        """
        result = data
        for step in self.steps:
            result = step(result)
        return result

    def then(self, other: Callable) -> "Pipeline":
        """链式添加步骤

        Args:
            other: 要添加的处理步骤

        Returns:
            新的管道
        """
        return Pipeline(*self.steps, other)


def create_pipeline(*steps: Callable) -> Pipeline:
    """创建处理管道

    Args:
        *steps: 处理步骤函数列表

    Returns:
        Pipeline 对象
    """
    return Pipeline(*steps)
