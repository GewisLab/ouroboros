"""插件模板

当使用 scripts/generate_plugin.py 生成新插件时会创建类似此文件的代码。
请根据实际格式修改 TODO 部分。
"""

import json
from pathlib import Path
from typing import List, Dict, Any, Optional

from ouroboros.core.base import BaseConverter
from ouroboros.core.universal import UniversalDataset
from ouroboros.core.registry import ConverterRegistry
from ouroboros.core.exceptions import FormatError
from ouroboros.schema.annotation import BoundingBox, Annotation, Category, Image
from ouroboros.schema.dataset import UniversalDatasetSchema, DatasetMetadata


@ConverterRegistry.register("{{format_name}}")
class {{class_name}}(BaseConverter):
    """{{format_name_upper}} 格式转换器

    支持与 UniversalDataset 之间的双向转换。
    """

    format_name = "{{format_name}}"
    file_extensions = [".{{extension}}"]
    description = "{{format_name_upper}} 格式转换器"

    @property
    def dependencies(self) -> List[str]:
        """可选依赖列表"""
        return []

    def to_universal(self, source: Path) -> UniversalDataset:
        """将 {{format_name_upper}} 格式转换为 UniversalDataset

        Args:
            source: 源文件路径

        Returns:
            UniversalDataset 对象
        """
        path = Path(source)
        self.validate(path)

        # TODO: 实现格式读取逻辑
        # 1. 读取原始格式数据
        # 2. 转换为 Pydantic 模型
        # 3. 构建 Schema
        # 4. 返回 UniversalDataset

        raise NotImplementedError("请实现 to_universal 方法")

    def from_universal(self, dataset: UniversalDataset, target: Path) -> None:
        """将 UniversalDataset 转换为 {{format_name_upper}} 格式

        Args:
            dataset: UniversalDataset 对象
            target: 目标文件路径
        """
        path = Path(target)
        path.parent.mkdir(parents=True, exist_ok=True)

        # TODO: 实现格式写入逻辑
        # 1. 从 UniversalDataset 提取数据
        # 2. 转换为目标格式
        # 3. 写入文件

        raise NotImplementedError("请实现 from_universal 方法")

    def validate(self, source: Path) -> bool:
        """验证格式是否合法

        Args:
            source: 文件路径

        Returns:
            是否合法
        """
        if not source.exists():
            raise FormatError(f"文件不存在: {source}", self.format_name)

        if source.suffix.lower() not in self.file_extensions:
            raise FormatError(
                f"期望扩展名: {self.file_extensions}",
                self.format_name
            )

        return True

    def detect_format(self, path: Path) -> bool:
        """检测是否为该格式

        Args:
            path: 文件路径

        Returns:
            是否为该格式
        """
        return False
