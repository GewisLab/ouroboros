"""Ouroboros 异常类定义"""


class OuroborosError(Exception):
    """Ouroboros 基础异常类"""

    def __init__(self, message: str = ""):
        self.message = message
        super().__init__(self.message)


class DependencyError(OuroborosError):
    """依赖缺失异常

    当可选依赖包未安装时抛出，并提供友好的安装提示。
    """

    def __init__(self, package: str, extra: str = None):
        self.package = package
        self.extra = extra
        if extra:
            message = f"可选依赖 '{package}' 未安装。请运行: pip install ouroboros[{extra}]"
        else:
            message = f"依赖 '{package}' 未安装。请运行: pip install {package}"
        super().__init__(message)


class FormatError(OuroborosError):
    """格式错误异常

    当数据格式不符合预期时抛出。
    """

    def __init__(self, message: str, format_name: str = None):
        self.format_name = format_name
        full_message = f"格式错误"
        if format_name:
            full_message += f" ({format_name})"
        if message:
            full_message += f": {message}"
        super().__init__(full_message)


class ValidationError(OuroborosError):
    """验证失败异常

    当数据验证失败时抛出。
    """

    def __init__(self, message: str, field: str = None):
        self.field = field
        full_message = f"验证失败"
        if field:
            full_message += f" (字段: {field})"
        if message:
            full_message += f": {message}"
        super().__init__(full_message)


class SchemaError(OuroborosError):
    """Schema 错误异常

    当 Schema 定义或验证出错时抛出。
    """

    def __init__(self, message: str):
        super().__init__(f"Schema 错误: {message}")


class PluginError(OuroborosError):
    """插件错误异常

    当插件加载或执行出错时抛出。
    """

    def __init__(self, message: str, plugin_name: str = None):
        self.plugin_name = plugin_name
        full_message = f"插件错误"
        if plugin_name:
            full_message += f" ({plugin_name})"
        if message:
            full_message += f": {message}"
        super().__init__(full_message)


class PipelineError(OuroborosError):
    """管道错误异常

    当管道执行出错时抛出。
    """

    def __init__(self, message: str, step: str = None):
        self.step = step
        full_message = f"管道执行错误"
        if step:
            full_message += f" (步骤: {step})"
        if message:
            full_message += f": {message}"
        super().__init__(full_message)


class ConversionError(OuroborosError):
    """转换错误异常

    当格式转换过程中出错时抛出。
    """

    def __init__(
        self,
        message: str,
        source_format: str = None,
        target_format: str = None
    ):
        self.source_format = source_format
        self.target_format = target_format
        full_message = f"转换错误"
        if source_format and target_format:
            full_message += f" ({source_format} -> {target_format})"
        elif source_format:
            full_message += f" (源格式: {source_format})"
        elif target_format:
            full_message += f" (目标格式: {target_format})"
        if message:
            full_message += f": {message}"
        super().__init__(full_message)


class StreamError(OuroborosError):
    """流处理错误异常

    当流式处理过程中出错时抛出。
    """

    def __init__(self, message: str):
        super().__init__(f"流处理错误: {message}")


class RegistryError(OuroborosError):
    """注册表错误异常

    当格式注册或查找出错时抛出。
    """

    def __init__(self, message: str, format_name: str = None):
        self.format_name = format_name
        full_message = f"注册表错误"
        if format_name:
            full_message += f" (格式: {format_name})"
        if message:
            full_message += f": {message}"
        super().__init__(full_message)
