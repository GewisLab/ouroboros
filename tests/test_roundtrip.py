"""Round-trip 测试框架

验证格式转换的数据一致性：A -> UniversalDataset -> A
"""

import json
import tempfile
from pathlib import Path
from typing import List, Dict, Any, Type, Optional, Callable
import pytest

from ouroboros.core.base import BaseConverter
from ouroboros.core.universal import UniversalDataset
from ouroboros.core.registry import ConverterRegistry


class RoundtripTestResult:
    """往返测试结果"""

    def __init__(
        self,
        format_name: str,
        source_file: Path,
        target_file: Path,
        original_dataset: UniversalDataset,
        result_dataset: UniversalDataset,
        passed: bool,
        errors: List[str],
        metadata_comparison: Optional[Dict[str, Any]] = None,
    ):
        self.format_name = format_name
        self.source_file = source_file
        self.target_file = target_file
        self.original_dataset = original_dataset
        self.result_dataset = result_dataset
        self.passed = passed
        self.errors = errors
        self.metadata_comparison = metadata_comparison or {}

    def __repr__(self) -> str:
        status = "PASSED" if self.passed else "FAILED"
        return f"<RoundtripTestResult {self.format_name}: {status}>"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "format": self.format_name,
            "passed": self.passed,
            "errors": self.errors,
            "original": {
                "images": self.original_dataset.num_images,
                "annotations": self.original_dataset.num_annotations,
                "categories": self.original_dataset.num_categories,
            },
            "result": {
                "images": self.result_dataset.num_images,
                "annotations": self.result_dataset.num_annotations,
                "categories": self.result_dataset.num_categories,
            },
            "metadata_comparison": self.metadata_comparison,
        }


class RoundtripTester:
    """往返测试器

    Usage:
        tester = RoundtripTester()
        result = tester.test_format("coco", sample_file)
        print(result.passed)
    """

    def __init__(self, tolerance: float = 0.001):
        """初始化测试器

        Args:
            tolerance: 浮点数比较的容差
        """
        self.tolerance = tolerance
        self.results: List[RoundtripTestResult] = []

    def test_format(
        self,
        format_name: str,
        source_file: Path,
        converter_class: Optional[Type[BaseConverter]] = None,
    ) -> RoundtripTestResult:
        """测试指定格式的往返转换

        Args:
            format_name: 格式名称
            source_file: 源文件路径
            converter_class: 转换器类（如果为 None，从注册表获取）

        Returns:
            RoundtripTestResult 对象
        """
        if converter_class is None:
            converter_class = ConverterRegistry.get(format_name)

        converter = converter_class()

        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            target_file = tmp_path / f"roundtrip_output{source_file.suffix}"

            try:
                original_dataset = converter.to_universal(source_file)

                converter.from_universal(original_dataset, target_file)

                result_dataset = converter.to_universal(target_file)

                passed, errors, metadata = self._compare_datasets(
                    original_dataset,
                    result_dataset,
                    format_name,
                )

                result = RoundtripTestResult(
                    format_name=format_name,
                    source_file=source_file,
                    target_file=target_file,
                    original_dataset=original_dataset,
                    result_dataset=result_dataset,
                    passed=passed,
                    errors=errors,
                    metadata_comparison=metadata,
                )

            except Exception as e:
                result = RoundtripTestResult(
                    format_name=format_name,
                    source_file=source_file,
                    target_file=target_file,
                    original_dataset=None,
                    result_dataset=None,
                    passed=False,
                    errors=[str(e)],
                )

        self.results.append(result)
        return result

    def test_converter_class(
        self,
        converter_class: Type[BaseConverter],
        sample_data: UniversalDataset,
    ) -> RoundtripTestResult:
        """测试转换器类的往返转换（使用内存数据）

        Args:
            converter_class: 转换器类
            sample_data: 样本数据集

        Returns:
            RoundtripTestResult 对象
        """
        format_name = getattr(converter_class, "format_name", "unknown")

        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            target_file = tmp_path / f"roundtrip_test.{getattr(converter_class, 'file_extensions', ['.json'])[0]}"

            try:
                converter = converter_class()
                converter.from_universal(sample_data, target_file)

                result_dataset = converter.to_universal(target_file)

                passed, errors, metadata = self._compare_datasets(
                    sample_data,
                    result_dataset,
                    format_name,
                )

                result = RoundtripTestResult(
                    format_name=format_name,
                    source_file=Path("memory"),
                    target_file=target_file,
                    original_dataset=sample_data,
                    result_dataset=result_dataset,
                    passed=passed,
                    errors=errors,
                    metadata_comparison=metadata,
                )

            except Exception as e:
                result = RoundtripTestResult(
                    format_name=format_name,
                    source_file=Path("memory"),
                    target_file=target_file,
                    original_dataset=sample_data,
                    result_dataset=None,
                    passed=False,
                    errors=[str(e)],
                )

        self.results.append(result)
        return result

    def _compare_datasets(
        self,
        original: UniversalDataset,
        result: UniversalDataset,
        format_name: str,
    ) -> tuple:
        """比较两个数据集

        Returns:
            (passed, errors, metadata) 元组
        """
        errors = []
        metadata = {}

        if original.num_images != result.num_images:
            errors.append(
                f"图像数量不匹配: {original.num_images} vs {result.num_images}"
            )
        metadata["images"] = {
            "original": original.num_images,
            "result": result.num_images,
            "match": original.num_images == result.num_images,
        }

        if original.num_annotations != result.num_annotations:
            errors.append(
                f"标注数量不匹配: {original.num_annotations} vs {result.num_annotations}"
            )
        metadata["annotations"] = {
            "original": original.num_annotations,
            "result": result.num_annotations,
            "match": original.num_annotations == result.num_annotations,
        }

        if original.num_categories != result.num_categories:
            errors.append(
                f"类别数量不匹配: {original.num_categories} vs {result.num_categories}"
            )
        metadata["categories"] = {
            "original": original.num_categories,
            "result": result.num_categories,
            "match": original.num_categories == result.num_categories,
        }

        original_cats = {
            cat.name: cat.id
            for cat in original.schema.categories
        }
        result_cats = {
            cat.name: cat.id
            for cat in result.schema.categories
        }
        if original_cats != result_cats:
            errors.append("类别映射不匹配")
        metadata["category_mapping"] = {
            "original": original_cats,
            "result": result_cats,
            "match": original_cats == result_cats,
        }

        passed = len(errors) == 0
        return passed, errors, metadata

    def generate_report(self) -> str:
        """生成测试报告"""
        if not self.results:
            return "No test results available."

        lines = ["=" * 60]
        lines.append("Round-trip Test Report")
        lines.append("=" * 60)

        passed_count = sum(1 for r in self.results if r.passed)
        failed_count = len(self.results) - passed_count

        lines.append(f"\nSummary: {passed_count} passed, {failed_count} failed\n")

        for result in self.results:
            status = "✓ PASSED" if result.passed else "✗ FAILED"
            lines.append(f"\n{result.format_name}: {status}")

            if result.errors:
                lines.append("  Errors:")
                for error in result.errors:
                    lines.append(f"    - {error}")

            if result.metadata_comparison:
                lines.append("  Comparison:")
                for key, value in result.metadata_comparison.items():
                    match = value.get("match", "N/A")
                    lines.append(f"    - {key}: original={value.get('original')}, result={value.get('result')}, match={match}")

        return "\n".join(lines)


def create_sample_coco_dataset() -> UniversalDataset:
    """创建样本 COCO 数据集用于测试"""
    from ouroboros.schema.annotation import BoundingBox, Annotation, Category, Image
    from ouroboros.schema.dataset import UniversalDatasetSchema, DatasetMetadata

    categories = [
        Category(id=1, name="cat"),
        Category(id=2, name="dog"),
    ]

    images = [
        Image(id=1, file_name="image1.jpg", width=640, height=480),
        Image(id=2, file_name="image2.jpg", width=800, height=600),
    ]

    annotations = [
        Annotation(
            id=1,
            image_id=1,
            category_id=1,
            bbox=BoundingBox(x=100, y=100, width=200, height=150),
            area=30000,
        ),
        Annotation(
            id=2,
            image_id=1,
            category_id=2,
            bbox=BoundingBox(x=400, y=200, width=100, height=100),
            area=10000,
        ),
        Annotation(
            id=3,
            image_id=2,
            category_id=1,
            bbox=BoundingBox(x=50, y=50, width=300, height=250),
            area=75000,
        ),
    ]

    schema = UniversalDatasetSchema(
        metadata=DatasetMetadata(name="sample_coco"),
        images=images,
        annotations=annotations,
        categories=categories,
    )

    return UniversalDataset(schema=schema)


def test_coco_roundtrip():
    """测试 COCO 格式的往返转换"""
    tester = RoundtripTester()

    sample_dataset = create_sample_coco_dataset()

    from ouroboros.formats.coco_converter import CocoConverter
    result = tester.test_converter_class(CocoConverter, sample_dataset)

    print(tester.generate_report())

    assert result.passed, f"COCO roundtrip failed: {result.errors}"


if __name__ == "__main__":
    test_coco_roundtrip()
