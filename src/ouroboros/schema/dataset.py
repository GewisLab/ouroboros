"""数据集结构 Pydantic 模型定义"""

from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, ConfigDict

from ouroboros.schema.annotation import Image, Annotation, Category


class DatasetMetadata(BaseModel):
    """数据集元信息

    描述数据集的基本信息。
    """

    name: str = Field(..., description="数据集名称")
    version: str = Field(default="1.0", description="版本号")
    description: Optional[str] = Field(default=None, description="数据集描述")
    author: Optional[str] = Field(default=None, description="作者")
    license: Optional[str] = Field(default=None, description="许可证")
    url: Optional[str] = Field(default=None, description="数据集 URL")
    year: Optional[int] = Field(default=None, description="发布年份")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="自定义元数据")

    model_config = ConfigDict(frozen=True)

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        result = {
            "name": self.name,
            "version": self.version,
        }
        if self.description:
            result["description"] = self.description
        if self.author:
            result["author"] = self.author
        if self.license:
            result["license"] = self.license
        if self.url:
            result["url"] = self.url
        if self.year:
            result["year"] = self.year
        return result


class UniversalDatasetSchema(BaseModel):
    """通用数据集 Schema

    定义数据集的完整结构，包含图像、标注、类别等所有信息。
    这是所有格式转换的中间标准格式。
    """

    metadata: DatasetMetadata = Field(..., description="数据集元信息")
    images: List[Image] = Field(default_factory=list, description="图像列表")
    annotations: List[Annotation] = Field(default_factory=list, description="标注列表")
    categories: List[Category] = Field(default_factory=list, description="类别列表")
    info: Dict[str, Any] = Field(default_factory=dict, description="额外信息")

    model_config = ConfigDict(frozen=False)

    def get_image_by_id(self, image_id: int) -> Optional[Image]:
        """根据 ID 获取图像"""
        for img in self.images:
            if img.id == image_id:
                return img
        return None

    def get_annotations_by_image_id(self, image_id: int) -> List[Annotation]:
        """根据图像 ID 获取所有标注"""
        return [ann for ann in self.annotations if ann.image_id == image_id]

    def get_annotations_by_category_id(self, category_id: int) -> List[Annotation]:
        """根据类别 ID 获取所有标注"""
        return [ann for ann in self.annotations if ann.category_id == category_id]

    def get_category_by_id(self, category_id: int) -> Optional[Category]:
        """根据 ID 获取类别"""
        for cat in self.categories:
            if cat.id == category_id:
                return cat
        return None

    def get_category_by_name(self, name: str) -> Optional[Category]:
        """根据名称获取类别"""
        for cat in self.categories:
            if cat.name == name:
                return cat
        return None

    def num_images(self) -> int:
        """图像数量"""
        return len(self.images)

    def num_annotations(self) -> int:
        """标注数量"""
        return len(self.annotations)

    def num_categories(self) -> int:
        """类别数量"""
        return len(self.categories)

    def filter_by_category_names(self, names: List[str]) -> "UniversalDatasetSchema":
        """按类别名称过滤，返回新的数据集"""
        import copy

        new_schema = copy.deepcopy(self)
        name_to_id = {cat.name: cat.id for cat in self.categories if cat.name in names}
        new_schema.annotations = [
            ann
            for ann in new_schema.annotations
            if ann.category_id in name_to_id.values()
        ]
        new_schema.images = [
            img
            for img in new_schema.images
            if any(ann.image_id == img.id for ann in new_schema.annotations)
        ]
        new_schema.categories = [
            cat for cat in new_schema.categories if cat.name in names
        ]
        return new_schema

    def filter_by_image_ids(self, image_ids: List[int]) -> "UniversalDatasetSchema":
        """按图像 ID 列表过滤，返回新的数据集"""
        import copy

        new_schema = copy.deepcopy(self)
        new_schema.images = [
            img for img in new_schema.images if img.id in image_ids
        ]
        new_schema.annotations = [
            ann for ann in new_schema.annotations if ann.image_id in image_ids
        ]
        return new_schema

    def add_image(self, image: Image) -> None:
        """添加图像"""
        self.images.append(image)

    def add_annotation(self, annotation: Annotation) -> None:
        """添加标注"""
        self.annotations.append(annotation)

    def add_category(self, category: Category) -> None:
        """添加类别"""
        self.categories.append(category)

    def to_coco_dict(self) -> Dict[str, Any]:
        """转换为 COCO 格式字典"""
        return {
            "info": self.info,
            "licenses": [{"id": 1, "name": "Unknown", "url": ""}],
            "images": [img.to_coco_dict() for img in self.images],
            "annotations": [ann.to_coco_dict() for ann in self.annotations],
            "categories": [cat.to_coco_dict() for cat in self.categories],
        }

    def validate_consistency(self) -> List[str]:
        """验证数据一致性，返回错误列表"""
        errors = []

        image_ids = {img.id for img in self.images}
        annotation_image_ids = {ann.image_id for ann in self.annotations}
        for ann_img_id in annotation_image_ids:
            if ann_img_id not in image_ids:
                errors.append(f"标注 image_id={ann_img_id} 在图像列表中不存在")

        category_ids = {cat.id for cat in self.categories}
        annotation_category_ids = {ann.category_id for ann in self.annotations}
        for ann_cat_id in annotation_category_ids:
            if ann_cat_id not in category_ids:
                errors.append(f"标注 category_id={ann_cat_id} 在类别列表中不存在")

        for img in self.images:
            if img.width <= 0 or img.height <= 0:
                errors.append(f"图像 id={img.id} 尺寸无效: {img.width}x{img.height}")

        for ann in self.annotations:
            if ann.bbox:
                if ann.bbox.width <= 0 or ann.bbox.height <= 0:
                    errors.append(f"标注 id={ann.id} 边界框无效")
            if ann.area is not None and ann.area <= 0:
                errors.append(f"标注 id={ann.id} 面积无效: {ann.area}")

        return errors
