"""
Checkpoint mechanism for long-running pipeline tasks.

Provides fault tolerance through periodic state persistence,
allowing recovery from failures without restarting from scratch.
"""

import json
import time
import threading
from dataclasses import dataclass, field, asdict
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional, Callable, Iterator
from enum import Enum


class CheckpointStatus(Enum):
    """Checkpoint operation status."""
    SUCCESS = "success"
    FAILED = "failed"
    SKIPPED = "skipped"


@dataclass
class CheckpointState:
    """Represents a checkpoint state."""
    last_processed_index: int
    last_processed_id: Optional[str]
    processed_count: int
    error_count: int
    filtered_count: int
    timestamp: str
    stats: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ProcessingError:
    """Record of a processing error for later analysis."""
    index: int
    record_id: Optional[str]
    error_type: str
    error_message: str
    timestamp: str


class CheckpointManager:
    """Manages checkpoint persistence and recovery.

    Usage:
        manager = CheckpointManager("checkpoints/run1")

        # 尝试恢复之前的状态
        state = manager.load()
        start_index = state.last_processed_index + 1 if state else 0

        # 处理完成后保存 checkpoint
        manager.save(CheckpointState(
            last_processed_index=current_index,
            ...
        ))
    """

    def __init__(
        self,
        checkpoint_dir: str,
        keep_last_n: int = 3,
        auto_save_interval: int = 100
    ):
        """初始化 CheckpointManager

        Args:
            checkpoint_dir: checkpoint 文件存储目录
            keep_last_n: 保留最近 N 个 checkpoint（用于恢复）
            auto_save_interval: 自动保存间隔（处理记录数）
        """
        self.checkpoint_dir = Path(checkpoint_dir)
        self.checkpoint_dir.mkdir(parents=True, exist_ok=True)
        self.keep_last_n = keep_last_n
        self.auto_save_interval = auto_save_interval

        self._latest_link = self.checkpoint_dir / "latest.txt"
        self._lock = threading.Lock()

    def save(self, state: CheckpointState) -> CheckpointStatus:
        """保存 checkpoint

        Args:
            state: 要保存的状态

        Returns:
            CheckpointStatus
        """
        with self._lock:
            try:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                index = state.last_processed_index
                checkpoint_file = self.checkpoint_dir / f"checkpoint_{index}_{timestamp}.json"

                with open(checkpoint_file, 'w', encoding='utf-8') as f:
                    json.dump(asdict(state), f, indent=2, ensure_ascii=False)

                with open(self._latest_link, 'w', encoding='utf-8') as f:
                    f.write(str(checkpoint_file))

                self._cleanup_old_checkpoints()

                return CheckpointStatus.SUCCESS

            except Exception as e:
                return CheckpointStatus.FAILED

    def load(self) -> Optional[CheckpointState]:
        """加载最新的 checkpoint

        Returns:
            CheckpointState if found, None otherwise
        """
        with self._lock:
            if not self._latest_link.exists():
                return None

            try:
                with open(self._latest_link, 'r', encoding='utf-8') as f:
                    checkpoint_path = f.read().strip()

                if not checkpoint_path or not Path(checkpoint_path).exists():
                    return None

                with open(checkpoint_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)

                return CheckpointState(**data)

            except Exception:
                return None

    def _cleanup_old_checkpoints(self) -> None:
        """清理过旧的 checkpoint 文件"""
        checkpoints = sorted(
            self.checkpoint_dir.glob("checkpoint_*.json"),
            key=lambda p: p.stat().st_mtime,
            reverse=True
        )

        for old_checkpoint in checkpoints[self.keep_last_n:]:
            try:
                old_checkpoint.unlink()
            except OSError:
                pass

    def clear(self) -> None:
        """清除所有 checkpoints"""
        with self._lock:
            for checkpoint_file in self.checkpoint_dir.glob("checkpoint_*.json"):
                try:
                    checkpoint_file.unlink()
                except OSError:
                    pass

            if self._latest_link.exists():
                try:
                    self._latest_link.unlink()
                except OSError:
                    pass

    def get_latest_index(self) -> int:
        """获取最新处理的 index"""
        state = self.load()
        return state.last_processed_index if state else -1


class ErrorCollector:
    """收集处理过程中的错误，用于后续分析"""

    def __init__(self, max_errors: int = 1000):
        self.max_errors = max_errors
        self.errors: List[ProcessingError] = []
        self._lock = threading.Lock()

    def add(
        self,
        index: int,
        record_id: Optional[str],
        error: Exception
    ) -> None:
        """添加一个错误"""
        with self._lock:
            if len(self.errors) >= self.max_errors:
                self.errors.pop(0)

            self.errors.append(ProcessingError(
                index=index,
                record_id=record_id,
                error_type=type(error).__name__,
                error_message=str(error),
                timestamp=datetime.now().isoformat()
            ))

    def get_errors(self) -> List[ProcessingError]:
        """获取所有错误"""
        with self._lock:
            return self.errors.copy()

    def clear(self) -> None:
        """清除所有错误"""
        with self._lock:
            self.errors.clear()


class CheckpointablePipeline:
    """支持 checkpoint 的处理管道

    包装现有 Pipeline，添加自动 checkpoint 功能。

    Usage:
        pipeline = CheckpointablePipeline(
            base_pipeline=Pipeline(),
            checkpoint_dir="checkpoints/run1"
        )

        pipeline.execute(reader, writer)
    """

    def __init__(
        self,
        base_pipeline,
        checkpoint_dir: str,
        checkpoint_interval: int = 1000
    ):
        """初始化

        Args:
            base_pipeline: 基础 Pipeline 实例
            checkpoint_dir: checkpoint 存储目录
            checkpoint_interval: checkpoint 保存间隔（记录数）
        """
        self.pipeline = base_pipeline
        self.checkpoint_manager = CheckpointManager(checkpoint_dir)
        self.error_collector = ErrorCollector()
        self.checkpoint_interval = checkpoint_interval

    def execute(
        self,
        reader,
        writer,
        resume: bool = True,
        on_error: Optional[Callable[[Exception, Any], None]] = None
    ) -> Dict[str, Any]:
        """执行管道，支持 checkpoint 恢复

        Args:
            reader: 数据读取器
            writer: 数据写入器
            resume: 是否从 checkpoint 恢复
            on_error: 错误回调 (error, record) -> None

        Returns:
            执行统计信息
        """
        start_index = 0
        if resume:
            state = self.checkpoint_manager.load()
            if state:
                start_index = state.last_processed_index + 1
                self.error_collector.errors = [
                    ProcessingError(
                        index=e['index'],
                        record_id=e.get('record_id'),
                        error_type=e['error_type'],
                        error_message=e['error_message'],
                        timestamp=e['timestamp']
                    ) for e in state.stats.get('errors', [])
                ]

        processed_count = 0
        error_count = 0
        filtered_count = 0
        current_index = 0

        try:
            with writer:
                for record in reader.read_stream():
                    current_index += 1

                    if current_index <= start_index:
                        continue

                    try:
                        result = self.pipeline.process_record(record)
                        if result is not None:
                            writer.write_batch([result])
                            processed_count += 1
                        else:
                            filtered_count += 1

                    except Exception as e:
                        error_count += 1
                        self.error_collector.add(
                            current_index,
                            record.get('id'),
                            e
                        )
                        if on_error:
                            on_error(e, record)

                    if current_index > start_index and (current_index - start_index) % self.checkpoint_interval == 0:
                        self._save_checkpoint(
                            current_index,
                            processed_count,
                            error_count,
                            filtered_count
                        )

                self._save_checkpoint(
                    current_index,
                    processed_count,
                    error_count,
                    filtered_count
                )

        finally:
            self.checkpoint_manager.clear()

        return {
            'processed': processed_count,
            'errors': error_count,
            'filtered': filtered_count,
            'total': current_index - start_index,
            'start_index': start_index,
            'end_index': current_index,
        }

    def _save_checkpoint(
        self,
        last_index: int,
        processed: int,
        errors: int,
        filtered: int
    ) -> None:
        """保存 checkpoint"""
        state = CheckpointState(
            last_processed_index=last_index,
            last_processed_id=None,
            processed_count=processed,
            error_count=errors,
            filtered_count=filtered,
            timestamp=datetime.now().isoformat(),
            stats={
                'errors': [
                    asdict(e) for e in self.error_collector.get_errors()
                ]
            }
        )
        self.checkpoint_manager.save(state)


class ProgressTracker:
    """跟踪处理进度，用于进度条和 ETA 计算"""

    def __init__(
        self,
        total: Optional[int] = None,
        update_interval: float = 0.5
    ):
        self.total = total
        self.update_interval = update_interval
        self.processed = 0
        self.errors = 0
        self.filtered = 0
        self.start_time = time.time()
        self.last_update = self.start_time
        self._lock = threading.Lock()

    def update(self, n: int = 1, errors: int = 0, filtered: int = 0) -> None:
        """更新进度"""
        with self._lock:
            self.processed += n
            self.errors += errors
            self.filtered += filtered
            self.last_update = time.time()

    def get_rate(self) -> float:
        """获取处理速率 (records/sec)"""
        with self._lock:
            elapsed = time.time() - self.start_time
            if elapsed <= 0:
                return 0.0
            return self.processed / elapsed

    def get_eta(self) -> Optional[float]:
        """获取预估剩余时间 (秒)"""
        with self._lock:
            if self.total is None:
                return None

            remaining = self.total - self.processed
            rate = self.get_rate()

            if rate <= 0:
                return None

            return remaining / rate

    def get_progress(self) -> float:
        """获取进度百分比 (0.0 ~ 1.0)"""
        with self._lock:
            if self.total is None or self.total == 0:
                return 0.0
            return self.processed / self.total

    def format_eta(self) -> str:
        """格式化 ETA 为可读字符串"""
        eta = self.get_eta()
        if eta is None:
            return "?"

        hours = int(eta // 3600)
        minutes = int((eta % 3600) // 60)
        seconds = int(eta % 60)

        if hours > 0:
            return f"{hours:02d}:{minutes:02d}:{seconds:02d}"
        elif minutes > 0:
            return f"{minutes:02d}:{seconds:02d}"
        else:
            return f"{seconds}s"
