#!/usr/bin/env python3
"""插件生成器

根据模板生成新的格式转换器插件。

Usage:
    python scripts/generate_plugin.py --format yolo --path src/ouroboros/formats

    python scripts/generate_plugin.py --format custom --interactive
"""

import argparse
import os
import sys
from pathlib import Path
from typing import Optional


def get_template(format_name: str, class_name: str, file_ext: str) -> str:
    """获取插件模板"""
    return f'''"""{{format_name_upper}} 格式转换器

基于 BaseConverter 的标准化接口实现。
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


@ConverterRegistry.register("{format_name}")
class {class_name}(BaseConverter):
    """{format_name_upper} 格式转换器

    支持与 UniversalDataset 之间的双向转换。
    """

    format_name = "{format_name}"
    file_extensions = [".{file_ext}"]
    description = "{format_name_upper} 格式转换器"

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

        # 示例（需要根据实际格式修改）：
        # with open(path) as f:
        #     data = json.load(f)
        #
        # categories = [Category(**cat) for cat in data.get("categories", [])]
        # images = [Image(**img) for img in data.get("images", [])]
        # annotations = [Annotation(**ann) for ann in data.get("annotations", [])]
        #
        # schema = UniversalDatasetSchema(
        #     metadata=DatasetMetadata(name=path.stem),
        #     images=images,
        #     annotations=annotations,
        #     categories=categories,
        # )
        #
        # return UniversalDataset(schema=schema, data_path=path.parent)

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

        # 示例（需要根据实际格式修改）：
        # data = {{
        #     "categories": [cat.model_dump() for cat in dataset.schema.categories],
        #     "images": [img.model_dump() for img in dataset.schema.images],
        #     "annotations": [ann.model_dump() for ann in dataset.schema.annotations],
        # }}
        #
        # with open(path, "w") as f:
        #     json.dump(data, f, indent=2)

        raise NotImplementedError("请实现 from_universal 方法")

    def validate(self, source: Path) -> bool:
        """验证格式是否合法

        Args:
            source: 文件路径

        Returns:
            是否合法
        """
        if not source.exists():
            raise FormatError(f"文件不存在: {{source}}", self.format_name)

        if source.suffix.lower() not in self.file_extensions:
            raise FormatError(
                f"期望扩展名: {{self.file_extensions}}",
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
        # TODO: 实现格式检测逻辑
        return False
'''


def to_class_name(format_name: str) -> str:
    """将格式名称转换为类名"""
    parts = format_name.replace("-", "_").replace(" ", "_").split("_")
    return "".join(p.capitalize() for p in parts if p) + "Converter"


def to_file_ext(format_name: str) -> str:
    """根据格式名称推断文件扩展名"""
    ext_map = {
        "coco": "json",
        "yolo": "txt",
        "voc": "xml",
        "alpaca": "json",
        "sharegpt": "jsonl",
        "csv": "csv",
        "parquet": "parquet",
    }
    return ext_map.get(format_name.lower(), format_name.lower()[:3])


def generate_plugin(
    format_name: str,
    output_path: Optional[Path] = None,
    force: bool = False,
) -> Path:
    """生成插件文件

    Args:
        format_name: 格式名称
        output_path: 输出目录（默认：src/ouroboros/formats）
        force: 是否覆盖已存在的文件

    Returns:
        生成的插件文件路径
    """
    if output_path is None:
        output_path = Path("src/ouroboros/formats")

    output_path = Path(output_path)
    output_path.mkdir(parents=True, exist_ok=True)

    file_name = f"{format_name}_converter.py"
    file_path = output_path / file_name

    if file_path.exists() and not force:
        print(f"文件已存在: {file_path}")
        print("使用 --force 覆盖")
        return file_path

    class_name = to_class_name(format_name)
    file_ext = to_file_ext(format_name)
    template = get_template(format_name, class_name, file_ext)

    with open(file_path, "w", encoding="utf-8") as f:
        f.write(template)

    print(f"生成插件: {file_path}")
    print(f"类名: {class_name}")
    print(f"格式名称: {format_name}")
    print(f"文件扩展名: .{file_ext}")

    return file_path


def interactive_mode():
    """交互模式"""
    print("=" * 50)
    print("Ouroboros 插件生成器 - 交互模式")
    print("=" * 50)

    format_name = input("\n请输入格式名称（如 yolo, coco）: ").strip()
    if not format_name:
        print("格式名称不能为空")
        sys.exit(1)

    output_str = input("输出目录（直接回车使用默认目录）: ").strip()
    output_path = Path(output_str) if output_str else None

    force_str = input("是否覆盖已存在的文件？(y/N): ").strip().lower()
    force = force_str in ["y", "yes"]

    generate_plugin(format_name, output_path, force)


def main():
    parser = argparse.ArgumentParser(
        description="Ouroboros 插件生成器",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
Examples:
    # 基本用法
    python scripts/generate_plugin.py --format yolo

    # 指定输出目录
    python scripts/generate_plugin.py --format coco --path ./my_formats

    # 交互模式
    python scripts/generate_plugin.py --interactive

    # 覆盖已存在的文件
    python scripts/generate_plugin.py --format custom --force
''',
    )

    parser.add_argument(
        "--format",
        "-f",
        type=str,
        help="格式名称（如 yolo, coco）",
    )

    parser.add_argument(
        "--path",
        "-p",
        type=str,
        help="输出目录路径",
    )

    parser.add_argument(
        "--force",
        action="store_true",
        help="覆盖已存在的文件",
    )

    parser.add_argument(
        "--interactive",
        "-i",
        action="store_true",
        help="交互模式",
    )

    args = parser.parse_args()

    if args.interactive:
        interactive_mode()
    elif args.format:
        output_path = Path(args.path) if args.path else None
        generate_plugin(args.format, output_path, args.force)
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
