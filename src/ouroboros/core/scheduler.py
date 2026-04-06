"""
Adaptive task scheduler for Ouroboros.

Provides intelligent worker allocation based on:
- Dataset size
- Record complexity
- System resource availability
- I/O characteristics
"""

import os
import threading
from dataclasses import dataclass
from typing import Optional
from pathlib import Path


@dataclass
class DatasetInfo:
    """Information about the dataset for scheduling decisions."""
    size_mb: float
    estimated_complexity: float
    is_io_bound: bool
    record_count: Optional[int] = None
    avg_record_size_kb: Optional[float] = None


class RuntimeMetrics:
    """收集运行时系统指标"""

    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
        return cls._instance

    @staticmethod
    def available_memory_gb() -> float:
        """获取可用内存 (GB)"""
        try:
            import psutil
            return psutil.virtual_memory().available / (1024 ** 3)
        except ImportError:
            return 8.0

    @staticmethod
    def total_memory_gb() -> float:
        """获取总内存 (GB)"""
        try:
            import psutil
            return psutil.virtual_memory().total / (1024 ** 3)
        except ImportError:
            return 16.0

    @staticmethod
    def cpu_count() -> int:
        """获取 CPU 核心数"""
        return os.cpu_count() or 1

    @staticmethod
    def cpu_usage_percent() -> float:
        """获取 CPU 使用率"""
        try:
            import psutil
            return psutil.cpu_percent(interval=0.1)
        except ImportError:
            return 50.0

    @staticmethod
    def disk_io_rate_mbps() -> float:
        """估算磁盘 IO 速率 (MB/s)"""
        return 100.0


class AdaptiveScheduler:
    """自适应调度器 - 根据运行时指标动态调整 worker 数

    设计原则:
    1. I/O 密集型任务不需要太多 workers（受磁盘限制）
    2. CPU 密集型任务可以充分利用多核
    3. 内存紧张时减少并行度避免 OOM
    4. 复杂度高的任务需要更多内存，减少并行度
    """

    def __init__(self):
        self.metrics = RuntimeMetrics()

    def calculate_optimal_workers(self, dataset_info: DatasetInfo) -> int:
        """根据数据集信息计算最优 worker 数

        Args:
            dataset_info: 数据集特征信息

        Returns:
            最优 worker 数量
        """
        cpu_count = self.metrics.cpu_count()
        available_memory = self.metrics.available_memory_gb()

        worker_count = self._calculate_base_workers(
            dataset_info.size_mb,
            cpu_count
        )

        worker_count = self._adjust_for_complexity(
            worker_count,
            dataset_info.estimated_complexity,
            cpu_count
        )

        worker_count = self._adjust_for_memory(
            worker_count,
            dataset_info.size_mb,
            available_memory
        )

        worker_count = self._adjust_for_io_bound(
            worker_count,
            dataset_info.is_io_bound
        )

        return max(1, min(worker_count, cpu_count))

    def _calculate_base_workers(self, size_mb: float, cpu_count: int) -> int:
        """根据数据大小估算基础 worker 数"""
        if size_mb < 100:
            return 2
        elif size_mb < 1000:
            return max(2, min(cpu_count // 2, 4))
        elif size_mb < 10000:
            return max(2, min(cpu_count - 1, 8))
        else:
            return max(2, min(cpu_count - 1, cpu_count))

    def _adjust_for_complexity(
        self,
        worker_count: int,
        complexity: float,
        cpu_count: int
    ) -> int:
        """根据数据复杂度调整

        复杂度高（嵌套 JSON、大字段）意味着每个记录处理更耗时，
        需要减少并行度避免内存压力。
        """
        if complexity > 0.8:
            return max(1, worker_count // 2)
        elif complexity > 0.5:
            return max(1, worker_count // 2 + 1)
        return worker_count

    def _adjust_for_memory(
        self,
        worker_count: int,
        size_mb: float,
        available_memory_gb: float
    ) -> int:
        """根据可用内存调整

        如果数据集大小超过可用内存的 50%，减少并行度
        """
        size_gb = size_mb / 1024

        if size_gb > available_memory_gb * 0.5:
            return max(1, min(worker_count, 2))
        elif size_gb > available_memory_gb * 0.3:
            return max(1, min(worker_count, cpu_count // 2))

        return worker_count

    def _adjust_for_io_bound(
        self,
        worker_count: int,
        is_io_bound: bool
    ) -> int:
        """根据 I/O 特性调整

        对于高 I/O 任务，过多 workers 反而会因为磁盘争用变慢
        """
        if is_io_bound:
            return max(1, min(worker_count, 4))
        return worker_count

    def estimate_processing_time(
        self,
        dataset_info: DatasetInfo,
        worker_count: int
    ) -> float:
        """估算处理时间（秒）

        这是一个粗略估算，用于进度条的 ETA 计算
        """
        base_time_per_mb = 0.1

        base_time = dataset_info.size_mb * base_time_per_mb

        complexity_factor = 1.0 + dataset_info.estimated_complexity
        io_factor = 1.5 if dataset_info.is_io_bound else 1.0

        parallel_efficiency = 0.8 if worker_count <= 4 else 0.7

        estimated_time = base_time * complexity_factor * io_factor / (worker_count * parallel_efficiency)

        return max(1.0, estimated_time)


def estimate_dataset_size(path: Path) -> float:
    """估算数据集大小 (MB)

    Args:
        path: 数据集路径

    Returns:
        大小（MB）
    """
    if path.is_file():
        return path.stat().st_size / (1024 * 1024)

    total_size = 0
    for item in path.rglob('*'):
        if item.is_file():
            total_size += item.stat().st_size

    return total_size / (1024 * 1024)


def detect_io_bound(path: Path, sample_size: int = 100) -> bool:
    """检测数据集是否为 I/O 密集型

    通过检查文件数量和平均文件大小来判断。
    小文件多意味着高 I/O（每次 open/close 开销量大）。
    """
    if path.is_file():
        return False

    files = list(path.rglob('*'))
    file_count = sum(1 for f in files if f.is_file())

    if file_count < 1000:
        return False

    total_size = sum(f.stat().st_size for f in files if f.is_file())
    avg_size = total_size / max(1, file_count) / (1024 * 1024)

    if avg_size < 0.01:
        return True

    return False


def estimate_complexity(path: Path) -> float:
    """估算数据集复杂度 (0.0 ~ 1.0)

    复杂度由以下因素决定：
    1. 嵌套深度（JSON 嵌套层数）
    2. 字段数量
    3. 平均记录大小

    Args:
        path: 数据集路径

    Returns:
        复杂度分数
    """
    import json

    complexity = 0.5

    try:
        if path.suffix == '.json':
            with open(path, 'r', encoding='utf-8') as f:
                data = json.load(f)

            if isinstance(data, list) and data:
                sample = data[0] if len(data) > 0 else {}
                field_count = len(sample.keys()) if isinstance(sample, dict) else 0

                complexity = min(1.0, 0.3 + field_count * 0.05)

                json_str = json.dumps(sample)
                size_kb = len(json_str) / 1024
                if size_kb > 100:
                    complexity = min(1.0, complexity + 0.2)

        elif path.is_dir():
            json_files = list(path.glob('*.json'))
            if json_files:
                sample_file = json_files[0]
                with open(sample_file, 'r', encoding='utf-8') as f:
                    try:
                        data = json.load(f)
                        if isinstance(data, list) and data:
                            sample = data[0]
                            field_count = len(sample.keys()) if isinstance(sample, dict) else 0
                            complexity = min(1.0, 0.3 + field_count * 0.05)
                    except json.JSONDecodeError:
                        complexity = 0.5

    except Exception:
        complexity = 0.5

    return complexity
