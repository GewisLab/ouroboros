"""标注数据结构 Pydantic 模型定义"""

from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, ConfigDict


class BoundingBox(BaseModel):
    """边界框

    使用标准边界框格式，坐标可以是绝对值或归一化值。
    """

    x: float = Field(..., description="左上角 X 坐标")
    y: float = Field(..., description="左上角 Y 坐标")
    width: float = Field(..., description="边界框宽度")
    height: float = Field(..., description="边界框高度")

    model_config = ConfigDict(frozen=True)

    def to_xyxy(self) -> List[float]:
        """转换为 [x1, y1, x2, y2] 格式"""
        return [self.x, self.y, self.x + self.width, self.y + self.height]

    def to_cxcywh(self) -> List[float]:
        """转换为 [cx, cy, w, h] 中心点格式"""
        return [
            self.x + self.width / 2,
            self.y + self.height / 2,
            self.width,
            self.height,
        ]

    @classmethod
    def from_xyxy(cls, xyxy: List[float]) -> "BoundingBox":
        """从 [x1, y1, x2, y2] 创建"""
        x1, y1, x2, y2 = xyxy
        return cls(x=x1, y=y1, width=x2 - x1, height=y2 - y1)

    @classmethod
    def from_cxcywh(cls, cxcywh: List[float]) -> "BoundingBox":
        """从 [cx, cy, w, h] 创建"""
        cx, cy, w, h = cxcywh
        return cls(x=cx - w / 2, y=cy - h / 2, width=w, height=h)


class RLE(BaseModel):
    """游程编码 (Run-Length Encoding)

    用于 COCO 格式的压缩标注表示。
    """

    counts: List[int] = Field(..., description="RLE 游程序列")
    size: List[int] = Field(..., description="原始尺寸 [height, width]")

    model_config = ConfigDict(frozen=True)

    def to_binary_mask(self) -> List[int]:
        """转换为二进制掩码"""
        mask = []
        for i, count in enumerate(self.counts):
            value = 0 if i % 2 == 0 else 1
            mask.extend([value] * count)
        return mask


class Keypoint(BaseModel):
    """关键点

    用于人体姿态估计等任务。
    """

    x: float = Field(..., description="关键点 X 坐标")
    y: float = Field(..., description="关键点 Y 坐标")
    v: int = Field(default=0, description="可见性: 0=未标注, 1=标注但不可见, 2=标注且可见")

    model_config = ConfigDict(frozen=True)

    def is_visible(self) -> bool:
        """关键点是否可见"""
        return self.v == 2


class Annotation(BaseModel):
    """标注记录

    表示一个图像的单个标注。
    """

    id: int = Field(..., description="标注唯一标识符")
    image_id: int = Field(..., description="所属图像 ID")
    category_id: int = Field(..., description="类别 ID")
    bbox: Optional[BoundingBox] = Field(default=None, description="边界框")
    area: Optional[float] = Field(default=None, description="区域面积")
    is_crowd: bool = Field(default=False, description="是否为人群/重叠标注")
    segmentation: Optional[List[List[float]]] = Field(
        default=None, description="分割多边形坐标列表"
    )
    keypoints: Optional[List[Keypoint]] = Field(
        default=None, description="关键点列表"
    )
    metadata: Dict[str, Any] = Field(default_factory=dict, description="自定义元数据")

    model_config = ConfigDict(frozen=False)

    def has_bbox(self) -> bool:
        """是否有边界框"""
        return self.bbox is not None

    def has_segmentation(self) -> bool:
        """是否有分割"""
        return self.segmentation is not None and len(self.segmentation) > 0

    def has_keypoints(self) -> bool:
        """有关键点"""
        return self.keypoints is not None and len(self.keypoints) > 0

    def to_coco_dict(self) -> Dict[str, Any]:
        """转换为 COCO 格式字典"""
        result = {
            "id": self.id,
            "image_id": self.image_id,
            "category_id": self.category_id,
        }
        if self.bbox:
            result["bbox"] = [
                self.bbox.x,
                self.bbox.y,
                self.bbox.width,
                self.bbox.height,
            ]
        if self.area is not None:
            result["area"] = self.area
        result["iscrowd"] = int(self.is_crowd)
        if self.segmentation:
            result["segmentation"] = self.segmentation
        if self.keypoints:
            kp_list = []
            for kp in self.keypoints:
                kp_list.extend([kp.x, kp.y, kp.v])
            result["keypoints"] = kp_list
        return result


class Category(BaseModel):
    """类别定义

    表示一个物体类别。
    """

    id: int = Field(..., description="类别唯一标识符")
    name: str = Field(..., description="类别名称")
    supercategory: Optional[str] = Field(default=None, description="父类别")
    color: Optional[str] = Field(default=None, description="可视化颜色 (hex)")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="自定义元数据")

    model_config = ConfigDict(frozen=True)

    def to_coco_dict(self) -> Dict[str, Any]:
        """转换为 COCO 格式字典"""
        result = {"id": self.id, "name": self.name}
        if self.supercategory:
            result["supercategory"] = self.supercategory
        if self.color:
            result["color"] = self.color
        return result


class Image(BaseModel):
    """图像元数据

    表示数据集中的一张图像。
    """

    id: int = Field(..., description="图像唯一标识符")
    file_name: str = Field(..., description="文件名")
    width: int = Field(..., description="图像宽度")
    height: int = Field(..., description="图像高度")
    license: Optional[int] = Field(default=None, description="许可证 ID")
    coco_url: Optional[str] = Field(default=None, description="COCO URL")
    flickr_url: Optional[str] = Field(default=None, description="Flickr URL")
    date_captured: Optional[str] = Field(default=None, description="捕获日期")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="自定义元数据")

    model_config = ConfigDict(frozen=False)

    @property
    def aspect_ratio(self) -> float:
        """宽高比"""
        return self.width / self.height if self.height > 0 else 0

    @property
    def file_extension(self) -> str:
        """文件扩展名"""
        import os

        return os.path.splitext(self.file_name)[1].lower()

    def to_coco_dict(self) -> Dict[str, Any]:
        """转换为 COCO 格式字典"""
        result = {
            "id": self.id,
            "file_name": self.file_name,
            "width": self.width,
            "height": self.height,
        }
        if self.license is not None:
            result["license"] = self.license
        if self.coco_url:
            result["coco_url"] = self.coco_url
        if self.flickr_url:
            result["flickr_url"] = self.flickr_url
        if self.date_captured:
            result["date_captured"] = self.date_captured
        return result
