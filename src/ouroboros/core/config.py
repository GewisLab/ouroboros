"""
Configuration management for Ouroboros.

Provides declarative configuration with YAML files.
Supports:
- Default configuration composition
- Environment variable overrides
- Configuration validation
"""

import os
import copy
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Any, List, Optional, Union
import yaml


@dataclass
class ConversionConfig:
    """Conversion step configuration."""
    src_format: str = "auto"
    dst_format: str = "coco"
    input_path: str = ""
    output_path: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            'src_format': self.src_format,
            'dst_format': self.dst_format,
            'input_path': self.input_path,
            'output_path': self.output_path,
        }


@dataclass
class ProcessingConfig:
    """Processing options configuration."""
    workers: int = 1
    batch_size: int = 32
    chunk_size: int = 32
    validate: bool = True
    checkpoint_dir: Optional[str] = None
    progress: bool = False


@dataclass
class FiltersConfig:
    """Filter options configuration."""
    min_area: Optional[float] = None
    max_area: Optional[float] = None
    labels: List[str] = field(default_factory=list)
    categories: List[int] = field(default_factory=list)


@dataclass
class LoggingConfig:
    """Logging configuration."""
    level: str = "INFO"
    progress: bool = True
    verbose: bool = False


@dataclass
class OuroborosConfig:
    """Main Ouroboros configuration container."""
    name: str = "conversion"
    description: str = ""

    conversion: ConversionConfig = field(default_factory=ConversionConfig)
    processing: ProcessingConfig = field(default_factory=ProcessingConfig)
    filters: FiltersConfig = field(default_factory=FiltersConfig)
    logging: LoggingConfig = field(default_factory=LoggingConfig)

    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            'name': self.name,
            'description': self.description,
            'conversion': self.conversion.to_dict(),
            'processing': self.processing.to_dict(),
            'filters': self.filters.to_dict(),
            'logging': self.logging.to_dict(),
            'metadata': self.metadata,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'OuroborosConfig':
        config = cls()
        config.name = data.get('name', 'conversion')
        config.description = data.get('description', '')

        if 'conversion' in data:
            conv = ConversionConfig(**data['conversion'])
            config.conversion = conv

        if 'processing' in data:
            proc = ProcessingConfig(**data['processing'])
            config.processing = proc

        if 'filters' in data:
            filt = FiltersConfig(**data['filters'])
            config.filters = filt

        if 'logging' in data:
            log = LoggingConfig(**data['logging'])
            config.logging = log

        config.metadata = data.get('metadata', {})

        return config

    def resolve_env_vars(self) -> None:
        """Resolve environment variables in configuration.

        Supports ${ENV_VAR} and ${ENV_VAR:default} syntax.
        """
        def resolve_value(val: Any) -> Any:
            if isinstance(val, str):
                if val.startswith('${') and val.endswith('}'):
                    env_expr = val[2:-1]
                    if ':' in env_expr:
                        env_name, default = env_expr.split(':', 1)
                        return os.environ.get(env_name.strip(), default.strip())
                    else:
                        return os.environ.get(env_expr.strip(), val)
            elif isinstance(val, dict):
                return {k: resolve_value(v) for k, v in val.items()}
            elif isinstance(val, list):
                return [resolve_value(v) for v in val]
            return val

        self.conversion = ConversionConfig(
            **{k: resolve_value(v) for k, v in self.conversion.to_dict().items()}
        )
        self.processing = ProcessingConfig(
            **{k: resolve_value(v) for k, v in self.processing.to_dict().items()}
        )
        self.filters = FiltersConfig(
            **{k: resolve_value(v) for k, v in self.filters.to_dict().items()}
        )

    def validate(self) -> List[str]:
        """Validate configuration.

        Returns:
            List of validation error messages (empty if valid)
        """
        errors = []

        if not self.conversion.input_path:
            errors.append("conversion.input_path is required")
        if not self.conversion.output_path:
            errors.append("conversion.output_path is required")
        if not self.conversion.dst_format:
            errors.append("conversion.dst_format is required")

        if self.processing.workers < 0:
            errors.append("processing.workers must be non-negative")

        if self.filters.min_area is not None and self.filters.min_area < 0:
            errors.append("filters.min_area must be non-negative")

        if self.filters.max_area is not None:
            if self.filters.min_area is not None:
                if self.filters.max_area < self.filters.min_area:
                    errors.append("filters.max_area must be >= filters.min_area")

        return errors


class ConfigLoader:
    """Configuration loader with YAML support."""

    DEFAULT_CONFIG_DIR = Path(__file__).parent.parent.parent / "configs"

    def __init__(self, config_dir: Optional[Union[str, Path]] = None):
        self.config_dir = Path(config_dir) if config_dir else self.DEFAULT_CONFIG_DIR

    def load(self, config_path: Union[str, Path]) -> OuroborosConfig:
        """Load configuration from YAML file.

        Args:
            config_path: Path to configuration file

        Returns:
            OuroborosConfig instance
        """
        config_path = Path(config_path)

        if not config_path.exists():
            raise FileNotFoundError(f"Configuration file not found: {config_path}")

        with open(config_path, 'r', encoding='utf-8') as f:
            data = yaml.safe_load(f) or {}

        config = OuroborosConfig.from_dict(data)

        config.resolve_env_vars()

        return config

    def load_with_defaults(
        self,
        config_path: Union[str, Path],
        default_config_name: str = "default.yaml"
    ) -> OuroborosConfig:
        """Load configuration with default values.

        Args:
            config_path: Path to configuration file
            default_config_name: Name of default config to load first

        Returns:
            OuroborosConfig with defaults applied
        """
        default_config_path = self.config_dir / default_config_name

        if default_config_path.exists():
            default_config = self.load(default_config_path)
        else:
            default_config = OuroborosConfig()

        user_config = self.load(config_path)

        merged = self._merge_configs(default_config, user_config)

        return merged

    def _merge_configs(
        self,
        base: OuroborosConfig,
        override: OuroborosConfig
    ) -> OuroborosConfig:
        """Merge two configurations, override takes precedence."""
        result = OuroborosConfig()
        result.name = override.name or base.name
        result.description = override.description or base.description

        result.conversion = ConversionConfig()
        result.conversion.src_format = override.conversion.src_format or base.conversion.src_format
        result.conversion.dst_format = override.conversion.dst_format or base.conversion.dst_format
        result.conversion.input_path = override.conversion.input_path or base.conversion.input_path
        result.conversion.output_path = override.conversion.output_path or base.conversion.output_path

        result.processing = ProcessingConfig()
        result.processing.workers = override.processing.workers or base.processing.workers
        result.processing.batch_size = override.processing.batch_size or base.processing.batch_size
        result.processing.chunk_size = override.processing.chunk_size or base.processing.chunk_size
        result.processing.validate = override.processing.validate
        result.processing.checkpoint_dir = override.processing.checkpoint_dir or base.processing.checkpoint_dir
        result.processing.progress = override.processing.progress

        result.filters = FiltersConfig()
        result.filters.min_area = override.filters.min_area if override.filters.min_area is not None else base.filters.min_area
        result.filters.max_area = override.filters.max_area if override.filters.max_area is not None else base.filters.max_area
        result.filters.labels = override.filters.labels or base.filters.labels
        result.filters.categories = override.filters.categories or base.filters.categories

        result.logging = LoggingConfig()
        result.logging.level = override.logging.level or base.logging.level
        result.logging.progress = override.logging.progress
        result.logging.verbose = override.logging.verbose

        result.metadata = {**base.metadata, **override.metadata}

        return result

    def save(self, config: OuroborosConfig, config_path: Union[str, Path]) -> None:
        """Save configuration to YAML file.

        Args:
            config: Configuration to save
            config_path: Path to save to
        """
        config_path = Path(config_path)
        config_path.parent.mkdir(parents=True, exist_ok=True)

        with open(config_path, 'w', encoding='utf-8') as f:
            yaml.dump(config.to_dict(), f, default_flow_style=False, allow_unicode=True)


def load_config(
    config_path: Union[str, Path],
    use_defaults: bool = True
) -> OuroborosConfig:
    """Convenience function to load configuration.

    Args:
        config_path: Path to configuration file
        use_defaults: Whether to load defaults first

    Returns:
        OuroborosConfig instance
    """
    loader = ConfigLoader()
    if use_defaults:
        return loader.load_with_defaults(config_path)
    return loader.load(config_path)


def create_default_config() -> OuroborosConfig:
    """Create a default configuration.

    Returns:
        Default OuroborosConfig
    """
    return OuroborosConfig()
