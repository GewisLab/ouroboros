"""Pipeline 执行器

执行声明式管道配置定义的数据处理流程。
"""

from typing import Dict, Any, Optional, List, Iterator, Union
from pathlib import Path
import logging

from ouroboros.core.pipeline_config import PipelineConfig, PipelineStep
from ouroboros.core.universal import UniversalDataset
from ouroboros.core.registry import ConverterRegistry
from ouroboros.core.exceptions import PipelineError
from ouroboros.core.stream import StreamManager


logger = logging.getLogger(__name__)


class PipelineExecutor:
    """管道执行器

    根据 PipelineConfig 执行数据处理管道。

    Usage:
        config = load_pipeline_config("pipeline.yaml")
        executor = PipelineExecutor(config)
        executor.execute()
    """

    def __init__(
        self,
        config: PipelineConfig,
        num_workers: int = 1,
        use_threads: bool = False,
        batch_size: int = 32,
    ):
        """初始化管道执行器

        Args:
            config: 管道配置
            num_workers: 并行工作进程数
            use_threads: 使用线程而非进程
            batch_size: 批处理大小
        """
        self.config = config
        self.num_workers = num_workers
        self.use_threads = use_threads
        self.batch_size = batch_size
        self.stream_manager = StreamManager(
            batch_size=batch_size,
            num_workers=num_workers,
            use_threads=use_threads,
        )
        self._current_dataset: Optional[UniversalDataset] = None
        self._results: List[Dict[str, Any]] = []

    def execute(self) -> Dict[str, Any]:
        """执行管道

        Returns:
            执行结果字典
        """
        errors = self.config.validate_steps()
        if errors:
            raise PipelineError(
                f"管道配置验证失败: {', '.join(errors)}",
                step="validation",
            )

        logger.info(f"开始执行管道: {self.config.name}")
        self._results = []
        self._current_dataset = None

        try:
            for i, step in enumerate(self.config.steps):
                logger.info(f"执行步骤 {i + 1}/{len(self.config.steps)}: {step.name}")
                self._execute_step(step)
                self._results.append({
                    "step": step.name,
                    "action": step.action,
                    "status": "success",
                })

            result = {
                "status": "success",
                "name": self.config.name,
                "num_steps": len(self.config.steps),
                "steps": self._results,
            }
            logger.info(f"管道执行成功: {self.config.name}")
            return result

        except Exception as e:
            logger.error(f"管道执行失败: {e}")
            self._results.append({
                "step": step.name,
                "action": step.action,
                "status": "error",
                "error": str(e),
            })
            raise PipelineError(
                f"管道执行失败 at 步骤 '{step.name}': {e}",
                step=step.name,
            )

    def _execute_step(self, step: PipelineStep) -> None:
        """执行单个步骤"""
        action = step.action
        params = step.get_params_dict()

        if action == "load":
            self._load_data(params)
        elif action == "filter":
            self._filter_data(params)
        elif action == "transform":
            self._transform_data(params)
        elif action == "save":
            self._save_data(params)
        else:
            raise PipelineError(f"不支持的动作: {action}", step=step.name)

    def _load_data(self, params: Dict[str, Any]) -> None:
        """加载数据"""
        format_name = params.get("format")
        path = params.get("path")
        options = params.get("options", {})

        if not format_name or not path:
            raise PipelineError("load 步骤必须指定 format 和 path", step="load")

        logger.info(f"加载数据: format={format_name}, path={path}")

        try:
            converter = ConverterRegistry.get_converter(format_name)
            self._current_dataset = converter.to_universal(path)
            logger.info(
                f"加载完成: images={self._current_dataset.num_images}, "
                f"annotations={self._current_dataset.num_annotations}"
            )
        except Exception as e:
            raise PipelineError(f"加载数据失败: {e}", step="load")

    def _filter_data(self, params: Dict[str, Any]) -> None:
        """过滤数据"""
        if self._current_dataset is None:
            raise PipelineError("没有已加载的数据，请先执行 load 步骤", step="filter")

        filter_type = params.get("type", "category")
        categories = params.get("categories")
        labels = params.get("labels")
        min_area = params.get("min_area")
        max_area = params.get("max_area")

        logger.info(f"过滤数据: type={filter_type}")

        original_count = len(self._current_dataset)

        if categories:
            category_ids = []
            for cat_name in categories:
                cat = self._current_dataset.schema.get_category_by_name(cat_name)
                if cat:
                    category_ids.append(cat.id)
            if category_ids:
                self._current_dataset = self._current_dataset.filter(
                    category_ids=category_ids
                )

        if labels:
            filtered_annotations = []
            for ann in self._current_dataset.schema.annotations:
                cat = self._current_dataset.schema.get_category_by_id(ann.category_id)
                if cat and cat.name in labels:
                    filtered_annotations.append(ann)

            img_ids = set(ann.image_id for ann in filtered_annotations)
            filtered_images = [
                img for img in self._current_dataset.schema.images
                if img.id in img_ids
            ]
            cat_ids = set(ann.category_id for ann in filtered_annotations)
            filtered_categories = [
                cat for cat in self._current_dataset.schema.categories
                if cat.id in cat_ids
            ]

            from ouroboros.schema.dataset import UniversalDatasetSchema
            new_schema = UniversalDatasetSchema(
                metadata=self._current_dataset.schema.metadata,
                images=filtered_images,
                annotations=filtered_annotations,
                categories=filtered_categories,
            )
            self._current_dataset = UniversalDataset(
                schema=new_schema,
                data_path=self._current_dataset.data_path,
            )

        if min_area is not None:
            filtered_annotations = [
                ann for ann in self._current_dataset.schema.annotations
                if ann.area is None or ann.area >= min_area
            ]
            img_ids = set(ann.image_id for ann in filtered_annotations)
            filtered_images = [
                img for img in self._current_dataset.schema.images
                if img.id in img_ids
            ]

            from ouroboros.schema.dataset import UniversalDatasetSchema
            new_schema = UniversalDatasetSchema(
                metadata=self._current_dataset.schema.metadata,
                images=filtered_images,
                annotations=filtered_annotations,
                categories=self._current_dataset.schema.categories,
            )
            self._current_dataset = UniversalDataset(
                schema=new_schema,
                data_path=self._current_dataset.data_path,
            )

        filtered_count = original_count - len(self._current_dataset)
        logger.info(f"过滤完成: 过滤了 {filtered_count} 条标注")

    def _transform_data(self, params: Dict[str, Any]) -> None:
        """转换数据"""
        if self._current_dataset is None:
            raise PipelineError("没有已加载的数据，请先执行 load 步骤", step="transform")

        transform_type = params.get("type")
        mapping = params.get("mapping", {})

        logger.info(f"转换数据: type={transform_type}")

        if transform_type == "map_category" and mapping:
            def map_category(record: Dict[str, Any]) -> Dict[str, Any]:
                ann = record.get("annotation", {})
                cat_id = ann.get("category_id")
                new_cat_id = mapping.get(cat_id)
                if new_cat_id is not None:
                    ann["category_id"] = new_cat_id
                record["annotation"] = ann
                return record

            self._current_dataset = self._current_dataset.transform(map_category)
            logger.info(f"类别映射完成: {mapping}")

        else:
            logger.warning(f"未知的转换类型或无映射: {transform_type}")

    def _save_data(self, params: Dict[str, Any]) -> None:
        """保存数据"""
        if self._current_dataset is None:
            raise PipelineError("没有已加载的数据，请先执行 load 步骤", step="save")

        format_name = params.get("format")
        path = params.get("path")
        options = params.get("options", {})

        if not format_name or not path:
            raise PipelineError("save 步骤必须指定 format 和 path", step="save")

        logger.info(f"保存数据: format={format_name}, path={path}")

        try:
            converter = ConverterRegistry.get_converter(format_name)
            converter.from_universal(self._current_dataset, path)
            logger.info(f"保存完成: {path}")
        except Exception as e:
            raise PipelineError(f"保存数据失败: {e}", step="save")

    def get_current_dataset(self) -> Optional[UniversalDataset]:
        """获取当前数据集"""
        return self._current_dataset

    def dry_run(self) -> Dict[str, Any]:
        """模拟执行（不实际处理数据）

        Returns:
            执行计划字典
        """
        errors = self.config.validate_steps()
        if errors:
            return {
                "status": "error",
                "errors": errors,
            }

        plan = {
            "status": "ready",
            "name": self.config.name,
            "description": self.config.description,
            "num_steps": len(self.config.steps),
            "steps": [
                {
                    "name": step.name,
                    "action": step.action,
                    "params": step.get_params_dict(),
                }
                for step in self.config.steps
            ],
        }
        return plan


def execute_pipeline(
    config_path: Union[str, Path],
    num_workers: int = 1,
    use_threads: bool = False,
) -> Dict[str, Any]:
    """便捷函数：从配置文件执行管道

    Args:
        config_path: 管道配置文件路径
        num_workers: 并行工作进程数
        use_threads: 使用线程而非进程

    Returns:
        执行结果字典
    """
    from ouroboros.core.pipeline_config import load_pipeline_config

    config = load_pipeline_config(config_path)
    executor = PipelineExecutor(
        config=config,
        num_workers=num_workers,
        use_threads=use_threads,
    )
    return executor.execute()
