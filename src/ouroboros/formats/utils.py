"""Ouroboros 工具模块

提供格式适配器的通用工具函数。
"""

from typing import Optional, Any, Dict, List, Callable, Type
import importlib
import importlib.util
from functools import wraps

from ouroboros.core.exceptions import DependencyError


def safe_import(module_name: str, package: Optional[str] = None) -> Optional[Any]:
    """安全导入可选依赖

    尝试导入模块，如果失败返回 None 而不抛出异常。

    Args:
        module_name: 模块名
        package: 包名（可选）

    Returns:
        模块对象，导入失败返回 None
    """
    try:
        return importlib.import_module(module_name, package)
    except ImportError:
        return None


def is_package_available(package_name: str) -> bool:
    """检查包是否可用

    Args:
        package_name: 包名

    Returns:
        是否可用
    """
    return importlib.util.find_spec(package_name) is not None


def require_dependency(
    package: str,
    extra: Optional[str] = None,
    message: Optional[str] = None
) -> Any:
    """检查依赖是否存在，不存在则抛出友好异常

    Args:
        package: 包名
        extra: 对应的 pip extra 名称（如 'cv', 'numpy' 等）
        message: 自定义错误消息

    Returns:
        模块对象

    Raises:
        DependencyError: 当依赖未安装时
    """
    if not is_package_available(package):
        if message:
            raise DependencyError(package, extra)
        if extra:
            raise DependencyError(
                package,
                extra,
            )
        raise DependencyError(package)

    return importlib.import_module(package)


def optional_import(
    module_name: str,
    package: Optional[str] = None,
    default: Any = None,
) -> Any:
    """可选导入，带默认值

    Args:
        module_name: 模块名
        package: 包名（可选）
        default: 导入失败时返回的默认值

    Returns:
        模块对象或默认值
    """
    module = safe_import(module_name, package)
    return module if module is not None else default


def get_dependency_extras() -> Dict[str, List[str]]:
    """获取所有可选依赖的 extra 映射

    Returns:
        extra 名称到包名列表的映射
    """
    return {
        "cv": ["cv2", "opencv-python"],
        "numpy": ["numpy"],
        "pandas": ["pandas"],
        "arrow": ["pyarrow"],
        "coco": ["pycocotools"],
        "tf": ["tensorflow"],
        "torch": ["torch"],
        "hdf5": ["h5py"],
        "sql": ["sqlalchemy"],
        "mysql": ["pymysql"],
        "postgres": ["psycopg2"],
    }


def check_dependencies(dependencies: List[str]) -> List[str]:
    """检查依赖列表，返回缺失的依赖

    Args:
        dependencies: 依赖包名列表

    Returns:
        缺失的依赖列表
    """
    missing = []
    for dep in dependencies:
        if not is_package_available(dep):
            missing.append(dep)
    return missing


def format_dependency_error(
    package: str,
    extra: Optional[str] = None,
    feature: Optional[str] = None
) -> str:
    """格式化依赖错误消息

    Args:
        package: 包名
        extra: pip extra 名称
        feature: 功能名称

    Returns:
        格式化的错误消息
    """
    if feature:
        msg = f"功能 '{feature}' 需要 '{package}'"
    else:
        msg = f"需要 '{package}'"

    if extra:
        msg += f"。请运行: pip install ouroboros[{extra}]"
    else:
        msg += f"。请运行: pip install {package}"

    return msg


def lazy_import(module_name: str, package: Optional[str] = None):
    """延迟导入装饰器

    创建一个延迟导入的代理对象，首次访问时导入模块。

    Args:
        module_name: 模块名
        package: 包名（可选）

    Returns:
        延迟导入代理
    """
    module_cache = {"module": None}

    class LazyImportProxy:
        def __getattr__(self, name: str) -> Any:
            if module_cache["module"] is None:
                module_cache["module"] = require_dependency(module_name, package)
            return getattr(module_cache["module"], name)

        def __call__(self, *args, **kwargs) -> Any:
            if module_cache["module"] is None:
                module_cache["module"] = require_dependency(module_name, package)
            return module_cache["module"](*args, **kwargs)

    return LazyImportProxy()


def dynamic_import(module_path: str) -> Any:
    """动态导入模块或对象

    支持导入格式：
    - "module" -> module
    - "module.class" -> module.Class
    - "module:class" -> module.Class

    Args:
        module_path: 模块路径

    Returns:
        导入的对象

    Raises:
        ImportError: 导入失败时
    """
    if ":" in module_path:
        module_path, attr_name = module_path.split(":", 1)
    elif "." in module_path:
        parts = module_path.rsplit(".", 1)
        if len(parts) > 1 and parts[1][0].isupper():
            module_path, attr_name = parts
        else:
            module_path = module_path
            attr_name = None
    else:
        attr_name = None

    module = importlib.import_module(module_path)

    if attr_name:
        return getattr(module, attr_name)
    return module


def discover_plugins(plugin_dir: str, base_class: Type) -> Dict[str, Type]:
    """发现插件目录中的插件

    Args:
        plugin_dir: 插件目录路径
        base_class: 插件需要继承的基类

    Returns:
        插件名到插件类的映射
    """
    import os
    import inspect

    plugins = {}
    plugin_path = os.path.join(plugin_dir, "plugins")

    if not os.path.exists(plugin_path):
        return plugins

    for filename in os.listdir(plugin_path):
        if filename.endswith(".py") and not filename.startswith("_"):
            module_name = filename[:-3]
            try:
                module = importlib.import_module(f"ouroboros.formats.plugins.{module_name}")
                for name, obj in inspect.getmembers(module, inspect.isclass):
                    if issubclass(obj, base_class) and obj is not base_class:
                        plugins[name] = obj
            except Exception:
                continue

    return plugins
