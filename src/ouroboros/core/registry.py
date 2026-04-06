"""Format Registry for Ouroboros.

This module provides the plugin registry system for format adapters,
based on CVAT's registry design.

Supported formats are registered via the `@exporter` and `@importer`
decorators, similar to CVAT's approach.

P1 新增：
- ConverterRegistry：统一的转换器注册表
- load_from_entry_points()：从 entry points 加载插件
"""

from typing import Dict, Type, Callable, Any, Optional, List, Iterator
from dataclasses import dataclass, field
from pathlib import Path
import importlib

from ouroboros.core.exceptions import RegistryError


@dataclass
class FormatInfo:
    """Information about a registered format."""

    name: str
    version: str
    ext: str
    display_name: str
    enabled: bool = True
    dimension: str = "2D"
    description: str = ""
    dependencies: List[str] = field(default_factory=list)


class ExporterRegistry:
    """Registry for format exporters.

    Exporters are registered via the `@exporter` decorator and can be
    retrieved by their display name.
    """

    _formats: Dict[str, Type] = {}
    _display_names: Dict[str, str] = {}

    @classmethod
    def register(
        cls,
        name: str,
        version: str,
        ext: str,
        display_name: Optional[str] = None,
        enabled: bool = True,
    ) -> Callable:
        """Decorator to register an exporter.

        Args:
            name: format name (e.g., "YOLO", "COCO")
            version: format version (e.g., "1.1")
            ext: file extension (e.g., "ZIP", "JSON")
            display_name: human-readable name (defaults to "{name} {version}")
            enabled: whether the format is enabled

        Returns:
            decorator function
        """

        def decorator(f_or_cls: Type) -> Type:
            _display_name = display_name or f"{name} {version}"

            if not hasattr(f_or_cls, "__call__"):
                raise ValueError(f"Exporter {name} must be callable")

            f_or_cls.NAME = name
            f_or_cls.VERSION = version
            f_or_cls.EXT = ext
            f_or_cls.DISPLAY_NAME = _display_name
            f_or_cls.ENABLED = enabled

            cls._formats[_display_name] = f_or_cls
            cls._display_names[name.lower()] = _display_name

            return f_or_cls

        return decorator

    @classmethod
    def get(cls, display_name: str) -> Type:
        """Get an exporter class by display name."""
        if display_name not in cls._formats:
            raise KeyError(
                f"Unknown exporter: {display_name}. "
                f"Available: {list(cls._formats.keys())}"
            )
        return cls._formats[display_name]

    @classmethod
    def get_by_name(cls, name: str) -> Type:
        """Get an exporter class by name (case-insensitive)."""
        display_name = cls._display_names.get(name.lower())
        if not display_name:
            raise KeyError(
                f"Unknown exporter name: {name}. "
                f"Available: {list(cls._display_names.keys())}"
            )
        return cls.get(display_name)

    @classmethod
    def list_formats(cls) -> Dict[str, FormatInfo]:
        """List all registered export formats."""
        result = {}
        for display_name, exporter_cls in cls._formats.items():
            result[display_name] = FormatInfo(
                name=exporter_cls.NAME,
                version=exporter_cls.VERSION,
                ext=exporter_cls.EXT,
                display_name=exporter_cls.DISPLAY_NAME,
                enabled=exporter_cls.ENABLED,
            )
        return result


class ImporterRegistry:
    """Registry for format importers.

    Importers are registered via the `@importer` decorator and can be
    retrieved by their display name.
    """

    _formats: Dict[str, Type] = {}
    _display_names: Dict[str, str] = {}

    @classmethod
    def register(
        cls,
        name: str,
        version: str,
        ext: str,
        display_name: Optional[str] = None,
        enabled: bool = True,
    ) -> Callable:
        """Decorator to register an importer.

        Args:
            name: format name (e.g., "YOLO", "COCO")
            version: format version (e.g., "1.1")
            ext: file extension (e.g., "ZIP", "JSON")
            display_name: human-readable name (defaults to "{name} {version}")
            enabled: whether the format is enabled

        Returns:
            decorator function
        """

        def decorator(f_or_cls: Type) -> Type:
            _display_name = display_name or f"{name} {version}"

            if not hasattr(f_or_cls, "__call__"):
                raise ValueError(f"Importer {name} must be callable")

            f_or_cls.NAME = name
            f_or_cls.VERSION = version
            f_or_cls.EXT = ext
            f_or_cls.DISPLAY_NAME = _display_name
            f_or_cls.ENABLED = enabled

            cls._formats[_display_name] = f_or_cls
            cls._display_names[name.lower()] = _display_name

            return f_or_cls

        return decorator

    @classmethod
    def get(cls, display_name: str) -> Type:
        """Get an importer class by display name."""
        if display_name not in cls._formats:
            raise KeyError(
                f"Unknown importer: {display_name}. "
                f"Available: {list(cls._formats.keys())}"
            )
        return cls._formats[display_name]

    @classmethod
    def get_by_name(cls, name: str) -> Type:
        """Get an importer class by name (case-insensitive)."""
        display_name = cls._display_names.get(name.lower())
        if not display_name:
            raise KeyError(
                f"Unknown importer name: {name}. "
                f"Available: {list(cls._display_names.keys())}"
            )
        return cls.get(display_name)

    @classmethod
    def list_formats(cls) -> Dict[str, FormatInfo]:
        """List all registered import formats."""
        result = {}
        for display_name, importer_cls in cls._formats.items():
            result[display_name] = FormatInfo(
                name=importer_cls.NAME,
                version=importer_cls.VERSION,
                ext=importer_cls.EXT,
                display_name=importer_cls.DISPLAY_NAME,
                enabled=importer_cls.ENABLED,
            )
        return result


class ConverterRegistry:
    """统一的转换器注册表

    支持通过 entry points 自动发现插件，
    也支持通过装饰器手动注册。

    P1 新增：支持 BaseConverter 架构的转换器注册。
    """

    _converters: Dict[str, Type] = {}
    _format_to_converter: Dict[str, str] = {}
    _aliases: Dict[str, str] = {}
    _initialized: bool = False

    @classmethod
    def register(
        cls,
        format_name: str,
        converter_class: Type = None,
        aliases: Optional[List[str]] = None,
    ) -> Callable:
        """注册转换器

        可以作为装饰器使用，也可以直接调用。

        Args:
            format_name: 格式名称
            converter_class: 转换器类
            aliases: 别名列表

        Returns:
            装饰器函数或 None
        """
        if converter_class is None:
            return cls._register_decorator(format_name, aliases or [])

        cls._converters[format_name] = converter_class
        cls._format_to_converter[format_name.lower()] = format_name

        for alias in aliases or []:
            cls._aliases[alias.lower()] = format_name

        return converter_class

    @classmethod
    def _register_decorator(cls, format_name: str, aliases: List[str]) -> Callable:
        """装饰器注册"""

        def decorator(converter_class: Type) -> Type:
            cls.register(format_name, converter_class, aliases)
            return converter_class

        return decorator

    @classmethod
    def get(cls, format_name: str) -> Type:
        """获取转换器类

        Args:
            format_name: 格式名称或别名

        Returns:
            转换器类

        Raises:
            RegistryError: 当格式不存在时
        """
        cls._ensure_initialized()

        normalized = format_name.lower()

        if normalized in cls._aliases:
            format_name = cls._aliases[normalized]

        if normalized in cls._format_to_converter:
            format_name = cls._format_to_converter[normalized]

        if format_name not in cls._converters:
            available = list(cls._converters.keys())
            raise RegistryError(
                f"Unknown format: {format_name}",
                format_name=format_name,
            )

        return cls._converters[format_name]

    @classmethod
    def get_converter(cls, format_name: str):
        """获取转换器实例

        Args:
            format_name: 格式名称

        Returns:
            转换器实例
        """
        converter_class = cls.get(format_name)
        return converter_class()

    @classmethod
    def list_formats(cls) -> List[str]:
        """列出所有已注册的格式

        Returns:
            格式名称列表
        """
        cls._ensure_initialized()
        return list(cls._converters.keys())

    @classmethod
    def list_all(cls) -> Dict[str, Dict[str, Any]]:
        """列出所有格式及其信息

        Returns:
            格式信息字典
        """
        cls._ensure_initialized()
        result = {}
        for name, converter_class in cls._converters.items():
            result[name] = {
                "name": name,
                "class": converter_class,
                "format_name": getattr(converter_class, "format_name", name),
                "file_extensions": getattr(converter_class, "file_extensions", []),
                "description": getattr(converter_class, "description", ""),
                "version": getattr(converter_class, "version", "1.0"),
            }
        return result

    @classmethod
    def has_format(cls, format_name: str) -> bool:
        """检查格式是否已注册

        Args:
            format_name: 格式名称

        Returns:
            是否已注册
        """
        cls._ensure_initialized()
        normalized = format_name.lower()
        return (
            normalized in cls._format_to_converter
            or normalized in cls._aliases
            or format_name in cls._converters
        )

    @classmethod
    def load_from_entry_points(cls, group: str = "ouroboros.converters") -> None:
        """从 entry points 加载插件

        从已安装包的 entry points 发现并注册转换器。

        Args:
            group: entry points 组名，默认 'ouroboros.converters'
        """
        try:
            from importlib.metadata import entry_points
        except ImportError:
            from importlib_metadata import entry_points

        try:
            eps = entry_points()
            if hasattr(eps, "select"):
                format_eps = eps.select(group=group)
            else:
                format_eps = eps.get(group, [])
        except Exception:
            format_eps = []

        for ep in format_eps:
            try:
                converter_class = ep.load()
                cls.register(ep.name, converter_class)
            except Exception:
                continue

        cls._initialized = True

    @classmethod
    def load_from_plugins_dir(cls, plugins_dir: Path) -> None:
        """从插件目录加载

        扫描指定目录下的 Python 文件，发现转换器类。

        Args:
            plugins_dir: 插件目录路径
        """
        if not plugins_dir.exists():
            return

        import inspect

        for filepath in plugins_dir.glob("*.py"):
            if filepath.name.startswith("_"):
                continue

            module_name = filepath.stem
            try:
                module = importlib.import_module(f"ouroboros.formats.plugins.{module_name}")

                for name, obj in inspect.getmembers(module, inspect.isclass):
                    if (
                        issubclass(obj, type)
                        and hasattr(obj, "format_name")
                        and obj is not cls
                    ):
                        cls.register(obj.format_name, obj)
            except Exception:
                continue

        cls._initialized = True

    @classmethod
    def _ensure_initialized(cls) -> None:
        """确保已初始化"""
        if not cls._initialized:
            cls.load_from_entry_points()
            cls._initialized = True

    @classmethod
    def reset(cls) -> None:
        """重置注册表（主要用于测试）"""
        cls._converters.clear()
        cls._format_to_converter.clear()
        cls._aliases.clear()
        cls._initialized = False


exporter = ExporterRegistry.register
importer = ImporterRegistry.register
converter = ConverterRegistry.register


def converter_registry(format_name: str, aliases: Optional[List[str]] = None):
    """转换器注册装饰器

    用法：
        @converter_registry("coco")
        class CocoConverter(BaseConverter):
            ...

    Args:
        format_name: 格式名称
        aliases: 别名列表
    """
    return ConverterRegistry.register(format_name, aliases=aliases)
