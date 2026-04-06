"""COCO 格式转换器 - P1 新架构参考实现

基于 BaseConverter 的标准化接口实现，
展示如何将现有格式适配新架构。
"""

import json
from pathlib import Path
from typing import Union, List, Dict, Any, Optional, Iterator

from ouroboros.core.base import BaseConverter
from ouroboros.core.universal import UniversalDataset
from ouroboros.core.registry import ConverterRegistry
from ouroboros.core.exceptions import FormatError, ValidationError
from ouroboros.schema.annotation import BoundingBox, Annotation, Category, Image
from ouroboros.schema.dataset import UniversalDatasetSchema, DatasetMetadata


@ConverterRegistry.register("coco")
class CocoConverter(BaseConverter):
    """COCO 格式转换器

    支持 COCO JSON 格式与 UniversalDataset 之间的双向转换。

    Usage:
        # 通过注册表使用
        converter = ConverterRegistry.get_converter("coco")
        dataset = converter.to_universal("./annotations.json")

        # 直接使用
        converter = CocoConverter()
        dataset = converter.to_universal("./annotations.json")
        converter.from_universal(dataset, "./output.json")

        # CLI 配合
        ouroboros convert input.json output.yaml --dst yolo
    """

    format_name = "coco"
    file_extensions = [".json"]
    description = "COCO 通用物体检测格式"
    version = "1.0"

    @property
    def dependencies(self) -> List[str]:
        """COCO 格式的可选依赖"""
        return []

    def to_universal(self, source: Union[str, Path]) -> UniversalDataset:
        """将 COCO JSON 转换为 UniversalDataset

        Args:
            source: COCO JSON 文件路径

        Returns:
            UniversalDataset 对象

        Raises:
            FormatError: 当格式不正确时
            ValidationError: 当数据验证失败时
        """
        path = Path(source)
        self.validate(path)

        with open(path, "r", encoding="utf-8") as f:
            coco_data = json.load(f)

        categories = self._parse_categories(coco_data.get("categories", []))
        images = self._parse_images(coco_data.get("images", []))
        annotations = self._parse_annotations(
            coco_data.get("annotations", []),
            categories
        )

        metadata = DatasetMetadata(
            name=path.stem,
            version="1.0",
            description="COCO 格式数据集",
        )

        schema = UniversalDatasetSchema(
            metadata=metadata,
            images=images,
            annotations=annotations,
            categories=categories,
            info=coco_data.get("info", {}),
        )

        return UniversalDataset(schema=schema, data_path=path.parent)

    def from_universal(self, dataset: UniversalDataset, target: Union[str, Path]) -> None:
        """将 UniversalDataset 转换为 COCO JSON

        Args:
            dataset: UniversalDataset 对象
            target: 目标 COCO JSON 文件路径

        Raises:
            FormatError: 当转换失败时
        """
        path = Path(target)
        path.parent.mkdir(parents=True, exist_ok=True)

        coco_data = {
            "info": dataset.schema.info or {
                "year": 2024, "version": "1.0", "description": "Converted by Ouroboros"
            },
            "licenses": [{"id": 1, "name": "Unknown", "url": ""}],
            "images": [],
            "annotations": [],
            "categories": [],
        }

        for img in dataset.schema.images:
            img_dict = img.to_coco_dict()
            img_dict.pop("id", None)
            coco_data["images"].append(img_dict)

        for cat in dataset.schema.categories:
            cat_dict = cat.to_coco_dict()
            cat_dict.pop("id", None)
            coco_data["categories"].append(cat_dict)

        for ann in dataset.schema.annotations:
            ann_dict = ann.to_coco_dict()
            ann_dict.pop("id", None)
            ann_dict["image_id"] = ann.image_id
            ann_dict["category_id"] = ann.category_id
            coco_data["annotations"].append(ann_dict)

        with open(path, "w", encoding="utf-8") as f:
            json.dump(coco_data, f, indent=2, ensure_ascii=False)

    def _parse_categories(self, coco_categories: List[Dict[str, Any]]) -> List[Category]:
        """解析 COCO categories 为 Category 列表"""
        categories = []
        for cat_data in coco_categories:
            category = Category(
                id=cat_data["id"],
                name=cat_data["name"],
                supercategory=cat_data.get("supercategory"),
                metadata={
                    "raw": cat_data,
                },
            )
            categories.append(category)
        return categories

    def _parse_images(self, coco_images: List[Dict[str, Any]]) -> List[Image]:
        """解析 COCO images 为 Image 列表"""
        images = []
        for img_data in coco_images:
            image = Image(
                id=img_data["id"],
                file_name=img_data["file_name"],
                width=img_data["width"],
                height=img_data["height"],
                license=img_data.get("license"),
                coco_url=img_data.get("coco_url"),
                flickr_url=img_data.get("flickr_url"),
                date_captured=img_data.get("date_captured"),
                metadata={"raw": img_data},
            )
            images.append(image)
        return images

    def _parse_annotations(
        self,
        coco_annotations: List[Dict[str, Any]],
        categories: List[Category]
    ) -> List[Annotation]:
        """解析 COCO annotations 为 Annotation 列表"""
        annotations = []
        for ann_data in coco_annotations:
            bbox_data = ann_data.get("bbox")
            bbox = None
            if bbox_data and len(bbox_data) == 4:
                bbox = BoundingBox(
                    x=bbox_data[0],
                    y=bbox_data[1],
                    width=bbox_data[2],
                    height=bbox_data[3],
                )

            segmentation_data = ann_data.get("segmentation")
            segmentation = None
            if segmentation_data and isinstance(segmentation_data, list):
                if len(segmentation_data) > 0:
                    segmentation = segmentation_data

            keypoints_data = ann_data.get("keypoints")
            keypoints = None
            if keypoints_data and isinstance(keypoints_data, list):
                keypoints = []
                for i in range(0, len(keypoints_data), 3):
                    from ouroboros.schema.annotation import Keypoint
                    keypoints.append(Keypoint(
                        x=keypoints_data[i],
                        y=keypoints_data[i + 1],
                        v=int(keypoints_data[i + 2]),
                    ))

            annotation = Annotation(
                id=ann_data["id"],
                image_id=ann_data["image_id"],
                category_id=ann_data["category_id"],
                bbox=bbox,
                area=ann_data.get("area"),
                is_crowd=bool(ann_data.get("iscrowd", 0)),
                segmentation=segmentation,
                keypoints=keypoints,
                metadata={"raw": ann_data},
            )
            annotations.append(annotation)
        return annotations

    def validate(self, source: Union[str, Path]) -> bool:
        """验证 COCO JSON 格式

        Args:
            source: 文件路径

        Returns:
            是否合法

        Raises:
            FormatError: 当格式不合法时
        """
        path = Path(source)
        if not path.exists():
            raise FormatError(f"文件不存在: {path}", self.format_name)

        if path.suffix.lower() != ".json":
            raise FormatError(f"COCO 格式需要 .json 扩展名", self.format_name)

        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)

            if "images" not in data:
                raise FormatError("缺少 'images' 字段", self.format_name)
            if "annotations" not in data:
                raise FormatError("缺少 'annotations' 字段", self.format_name)
            if "categories" not in data:
                raise FormatError("缺少 'categories' 字段", self.format_name)

            return True

        except json.JSONDecodeError as e:
            raise FormatError(f"JSON 解析失败: {e}", self.format_name)

    def detect_format(self, path: Union[str, Path]) -> bool:
        """检测是否为 COCO 格式

        Args:
            path: 文件路径

        Returns:
            是否为 COCO 格式
        """
        path = Path(path)
        if path.suffix.lower() != ".json":
            return False

        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            return (
                "images" in data
                and "annotations" in data
                and "categories" in data
            )
        except Exception:
            return False

    def read_schema(self, source: Union[str, Path]) -> Optional[UniversalDatasetSchema]:
        """快速读取 Schema（不读取完整数据）

        Args:
            source: 文件路径

        Returns:
            Schema 对象
        """
        try:
            path = Path(source)
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)

            categories = self._parse_categories(data.get("categories", []))
            images = self._parse_images(data.get("images", []))

            metadata = DatasetMetadata(
                name=path.stem,
                version="1.0",
            )

            return UniversalDatasetSchema(
                metadata=metadata,
                images=images,
                categories=categories,
            )
        except Exception:
            return None

    def get_metadata(self, source: Union[str, Path]) -> Dict[str, Any]:
        """获取数据集元信息

        Args:
            source: 文件路径

        Returns:
            元信息字典
        """
        path = Path(source)
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)

        return {
            "format": self.format_name,
            "version": self.version,
            "path": str(path),
            "num_images": len(data.get("images", [])),
            "num_annotations": len(data.get("annotations", [])),
            "num_categories": len(data.get("categories", [])),
        }
