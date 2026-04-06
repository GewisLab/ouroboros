"""BaseConverter 抽象基类定义

所有格式转换器必须继承此基类，实现标准化接口。
"""

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Union, List, Dict, Any, Optional

from ouroboros.core.exceptions import DependencyError, FormatError, ValidationError
from ouroboros.core.universal import UniversalDataset
from ouroboros.schema.dataset import UniversalDatasetSchema


class BaseConverter(ABC):
    """格式转换器抽象基类

    所有格式转换器必须继承此类并实现以下方法：
    - format_name: 格式名称属性
    - to_universal(): 将格式转换为通用中间表示
    - from_universal(): 将通用中间表示转换为格式
    """

    def __init__(self):
        """初始化转换器，检查依赖"""
        self._check_dependencies()

    @property
    @abstractmethod
    def format_name(self) -> str:
        """格式名称

        返回格式的唯一标识名称，如 'coco', 'yolo', 'alpaca'。
        子类必须实现此属性。
        """
        pass

    @property
    def file_extensions(self) -> List[str]:
        """支持的文件扩展名

        返回该格式支持的文件扩展名列表。
        子类可重写以添加更多扩展名。
        """
        return []

    @property
    def mime_types(self) -> List[str]:
        """支持的 MIME 类型

        返回该格式支持的 MIME 类型列表。
        子类可重写以添加更多类型。
        """
        return []

    @property
    def dependencies(self) -> List[str]:
        """所需的可选依赖

        返回该格式需要但非必须的可选依赖包名列表。
        如果依赖未安装，将抛出 DependencyError。
        子类可重写以指定依赖。
        """
        return []

    @property
    def description(self) -> str:
        """格式描述

        返回该格式的人类可读描述。
        子类可重写以提供更详细的描述。
        """
        return f"{self.format_name} 格式转换器"

    @property
    def version(self) -> str:
        """支持的格式版本

        返回该转换器支持的格式版本。
        子类可重写以指定版本。
        """
        return "1.0"

    def _check_dependencies(self) -> None:
        """检查依赖是否已安装

        检查所有声明的依赖是否可用。
        如果有依赖缺失，抛出 DependencyError。
        """
        for dep in self.dependencies:
            if not self._is_package_available(dep):
                dep_extra = self._get_dep_extra(dep)
                raise DependencyError(dep, dep_extra)

    def _is_package_available(self, package_name: str) -> bool:
        """检查包是否可用

        Args:
            package_name: 包名

        Returns:
            是否可用
        """
        import importlib.util

        return importlib.util.find_spec(package_name) is not None

    def _get_dep_extra(self, package_name: str) -> Optional[str]:
        """获取依赖对应的 extra 名称

        Args:
            package_name: 包名

        Returns:
            extra 名称，如果不存在则返回 None
        """
        extra_map = {
            "cv2": "cv",
            "numpy": "numpy",
            "pandas": "pandas",
            "pyarrow": "arrow",
            "pycocotools": "coco",
            "tensorflow": "tf",
            "torch": "torch",
            "h5py": "hdf5",
            "sqlalchemy": "sql",
            "pymysql": "mysql",
            "psycopg2": "postgres",
        }
        return extra_map.get(package_name)

    @abstractmethod
    def to_universal(self, source: Union[str, Path]) -> UniversalDataset:
        """将任意格式转换为通用中间表示

        Args:
            source: 源文件路径或路径对象

        Returns:
            UniversalDataset 通用中间表示对象

        Raises:
            FormatError: 当格式不正确时
            ValidationError: 当数据验证失败时
        """
        pass

    @abstractmethod
    def from_universal(self, dataset: UniversalDataset, target: Union[str, Path]) -> None:
        """将通用中间格式转换为任意格式

        Args:
            dataset: UniversalDataset 通用中间表示对象
            target: 目标文件路径或路径对象

        Raises:
            FormatError: 当格式转换失败时
        """
        pass

    def validate(self, source: Union[str, Path]) -> bool:
        """验证格式是否合法

        检查源文件是否符合该格式的规范。
        子类可重写以实现自定义验证逻辑。

        Args:
            source: 源文件路径或路径对象

        Returns:
            是否合法
        """
        path = Path(source)
        if not path.exists():
            raise FormatError(f"文件不存在: {path}", self.format_name)
        if self.file_extensions:
            if path.suffix.lower() not in self.file_extensions:
                raise FormatError(
                    f"文件扩展名不匹配，期望: {self.file_extensions}",
                    self.format_name,
                )
        return True

    def detect_format(self, path: Union[str, Path]) -> bool:
        """自动检测是否为该格式

        通过文件内容或其他特征检测是否为该格式。
        子类可重写以实现自定义检测逻辑。

        Args:
            path: 文件路径或路径对象

        Returns:
            是否为该格式
        """
        return False

    def read_schema(self, source: Union[str, Path]) -> Optional[UniversalDatasetSchema]:
        """读取数据集 Schema

        快速读取数据集的 Schema 信息，不读取完整数据。
        子类可重写以实现优化。

        Args:
            source: 源文件路径或路径对象

        Returns:
            数据集 Schema，如果不支持则返回 None
        """
        return None

    def get_metadata(self, source: Union[str, Path]) -> Dict[str, Any]:
        """获取数据集元信息

        快速获取数据集的基本元信息。
        子类可重写以实现自定义元信息提取。

        Args:
            source: 源文件路径或路径对象

        Returns:
            元信息字典
        """
        return {
            "format": self.format_name,
            "version": self.version,
            "path": str(source),
        }

    def __repr__(self) -> str:
        """字符串表示"""
        return f"<{self.__class__.__name__}(format={self.format_name})>"

    def __str__(self) -> str:
        """用户友好的字符串表示"""
        return f"{self.format_name} 转换器"
