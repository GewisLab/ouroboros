"""
Format Registry for Ouroboros.

This module provides the plugin registry system for format adapters,
based on CVAT's registry design.

Supported formats are registered via the `@exporter` and `@importer`
decorators, similar to CVAT's approach.
"""

from typing import Dict, Type, Callable, Any, Optional
from dataclasses import dataclass


@dataclass
class FormatInfo:
    """Information about a registered format."""
    name: str
    version: str
    ext: str
    display_name: str
    enabled: bool = True
    dimension: str = "2D"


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


exporter = ExporterRegistry.register
importer = ImporterRegistry.register
