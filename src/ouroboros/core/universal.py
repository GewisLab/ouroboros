"""UniversalDataset 通用中间表示

提供标准化的数据集表示，支持流式处理和批量操作。
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional, Iterator, Union, Callable, TYPE_CHECKING
from pathlib import Path

from ouroboros.schema.dataset import UniversalDatasetSchema, DatasetMetadata
from ouroboros.schema.annotation import Image, Annotation, Category

if TYPE_CHECKING:
    import pyarrow as pa
    import pandas as pd


@dataclass
class UniversalDataset:
    """通用中间表示

    标准化数据集格式，所有格式转换器都通过此格式进行中间转换。
    支持流式处理、批量操作和懒加载。
    支持 PyArrow RecordBatch 和 Pandas DataFrame 转换。
    """

    schema: UniversalDatasetSchema
    data_path: Optional[Path] = None
    _annotations_index: Dict[int, List[int]] = field(default_factory=dict, repr=False)
    _images_index: Dict[int, Image] = field(default_factory=dict, repr=False)
    _categories_index: Dict[int, Category] = field(default_factory=dict, repr=False)
    _batches: List["pa.RecordBatch"] = field(default_factory=list, repr=False)

    def __post_init__(self):
        """初始化后构建索引"""
        self._build_indices()

    def _build_indices(self) -> None:
        """构建索引以加速查询"""
        self._annotations_index.clear()
        self._images_index.clear()
        self._categories_index.clear()

        for img in self.schema.images:
            self._images_index[img.id] = img

        for cat in self.schema.categories:
            self._categories_index[cat.id] = cat

        for i, ann in enumerate(self.schema.annotations):
            if ann.image_id not in self._annotations_index:
                self._annotations_index[ann.image_id] = []
            self._annotations_index[ann.image_id].append(i)

    def __iter__(self) -> Iterator[Dict[str, Any]]:
        """迭代返回每条记录（标注 + 关联的图像和类别信息）"""
        for ann in self.schema.annotations:
            yield self._annotation_to_record(ann)

    def __len__(self) -> int:
        """数据集记录数（标注数量）"""
        return len(self.schema.annotations)

    def __bool__(self) -> bool:
        """数据集是否为空"""
        return len(self) > 0

    def _annotation_to_record(self, ann: Annotation) -> Dict[str, Any]:
        """将标注转换为完整记录"""
        image = self._images_index.get(ann.image_id)
        category = self._categories_index.get(ann.category_id)

        record = {
            "annotation": ann.model_dump(),
            "annotation_id": ann.id,
            "image_id": ann.image_id,
            "category_id": ann.category_id,
        }

        if image:
            record["image"] = image.model_dump()
            record["image_width"] = image.width
            record["image_height"] = image.height
            record["file_name"] = image.file_name

        if category:
            record["category"] = category.model_dump()
            record["category_name"] = category.name

        return record

    @property
    def num_images(self) -> int:
        """图像数量"""
        return len(self.schema.images)

    @property
    def num_annotations(self) -> int:
        """标注数量"""
        return len(self.schema.annotations)

    @property
    def num_categories(self) -> int:
        """类别数量"""
        return len(self.schema.categories)

    @property
    def metadata(self) -> DatasetMetadata:
        """数据集元信息"""
        return self.schema.metadata

    @property
    def batches(self) -> List["pa.RecordBatch"]:
        """获取 PyArrow RecordBatch 列表"""
        if not self._batches:
            self._batches = self._to_pyarrow_batches()
        return self._batches

    def get_image(self, image_id: int) -> Optional[Image]:
        """根据 ID 获取图像"""
        return self._images_index.get(image_id)

    def get_category(self, category_id: int) -> Optional[Category]:
        """根据 ID 获取类别"""
        return self._categories_index.get(category_id)

    def get_annotations_for_image(self, image_id: int) -> List[Annotation]:
        """获取图像的所有标注"""
        indices = self._annotations_index.get(image_id, [])
        return [self.schema.annotations[i] for i in indices]

    def get_annotations_for_category(self, category_id: int) -> List[Annotation]:
        """获取类别的所有标注"""
        return [ann for ann in self.schema.annotations if ann.category_id == category_id]

    def iter_images(self) -> Iterator[Image]:
        """迭代所有图像"""
        return iter(self.schema.images)

    def iter_annotations(self) -> Iterator[Annotation]:
        """迭代所有标注"""
        return iter(self.schema.annotations)

    def iter_categories(self) -> Iterator[Category]:
        """迭代所有类别"""
        return iter(self.schema.categories)

    def filter(
        self,
        category_ids: Optional[List[int]] = None,
        image_ids: Optional[List[int]] = None,
        has_bbox: bool = False,
        has_segmentation: bool = False,
        has_keypoints: bool = False,
    ) -> "UniversalDataset":
        """过滤数据集

        Args:
            category_ids: 要保留的类别 ID 列表
            image_ids: 要保留的图像 ID 列表
            has_bbox: 只保留有边界框的标注
            has_segmentation: 只保留有分割的标注
            has_keypoints: 只保留有关键点的标注

        Returns:
            过滤后的新数据集
        """
        filtered_annotations = []

        for ann in self.schema.annotations:
            if category_ids and ann.category_id not in category_ids:
                continue
            if image_ids and ann.image_id not in image_ids:
                continue
            if has_bbox and not ann.has_bbox():
                continue
            if has_segmentation and not ann.has_segmentation():
                continue
            if has_keypoints and not ann.has_keypoints():
                continue
            filtered_annotations.append(ann)

        filtered_image_ids = set(ann.image_id for ann in filtered_annotations)
        filtered_images = [img for img in self.schema.images if img.id in filtered_image_ids]

        filtered_category_ids = set(ann.category_id for ann in filtered_annotations)
        filtered_categories = [cat for cat in self.schema.categories if cat.id in filtered_category_ids]

        new_schema = UniversalDatasetSchema(
            metadata=self.schema.metadata,
            images=filtered_images,
            annotations=filtered_annotations,
            categories=filtered_categories,
            info=self.schema.info.copy(),
        )

        return UniversalDataset(schema=new_schema, data_path=self.data_path)

    def transform(self, func: Callable[[Dict[str, Any]], Dict[str, Any]]) -> "UniversalDataset":
        """对每条记录应用转换函数

        Args:
            func: 转换函数，接收记录字典，返回转换后的字典

        Returns:
            转换后的新数据集
        """
        from copy import deepcopy

        new_annotations = []
        for ann in self.schema.annotations:
            record = self._annotation_to_record(ann)
            transformed = func(record)
            new_ann = Annotation(**transformed["annotation"])
            new_annotations.append(new_ann)

        new_schema = UniversalDatasetSchema(
            metadata=deepcopy(self.schema.metadata),
            images=deepcopy(self.schema.images),
            annotations=new_annotations,
            categories=deepcopy(self.schema.categories),
            info=deepcopy(self.schema.info),
        )

        return UniversalDataset(schema=new_schema, data_path=self.data_path)

    def batch_iter(self, batch_size: int = 32) -> Iterator[List[Dict[str, Any]]]:
        """批量迭代

        Args:
            batch_size: 批量大小

        Yields:
            批量记录列表
        """
        batch = []
        for record in self:
            batch.append(record)
            if len(batch) >= batch_size:
                yield batch
                batch = []
        if batch:
            yield batch

    def split(
        self, ratios: List[float]
    ) -> List["UniversalDataset"]:
        """分割数据集

        Args:
            ratios: 分割比例列表，如 [0.8, 0.2] 表示 80% 训练，20% 测试

        Returns:
            分割后的数据集列表
        """
        assert sum(ratios) == 1.0, "分割比例总和必须为 1.0"
        assert all(0 < r < 1 for r in ratios), "所有比例必须在 (0, 1) 范围内"

        total = len(self)
        boundaries = [0]
        for r in ratios[:-1]:
            boundaries.append(int(boundaries[-1] + r * total))
        boundaries.append(total)

        datasets = []
        for i in range(len(ratios)):
            start, end = boundaries[i], boundaries[i + 1]
            ann_slice = self.schema.annotations[start:end]
            img_ids = set(ann.image_id for ann in ann_slice)
            cat_ids = set(ann.category_id for ann in ann_slice)

            images = [img for img in self.schema.images if img.id in img_ids]
            categories = [cat for cat in self.schema.categories if cat.id in cat_ids]

            new_schema = UniversalDatasetSchema(
                metadata=self.schema.metadata,
                images=images,
                annotations=ann_slice,
                categories=categories,
                info=self.schema.info.copy(),
            )
            datasets.append(UniversalDataset(schema=new_schema, data_path=self.data_path))

        return datasets

    def _to_pyarrow_batches(self, batch_size: int = 32) -> List["pa.RecordBatch"]:
        """转换为 PyArrow RecordBatch 列表

        Args:
            batch_size: 每个 batch 的行数

        Returns:
            RecordBatch 列表
        """
        try:
            import pyarrow as pa
        except ImportError:
            raise ImportError(
                "PyArrow 未安装。请运行: pip install pyarrow"
            )

        records = list(self)
        if not records:
            return []

        batches = []
        for i in range(0, len(records), batch_size):
            batch_records = records[i : i + batch_size]
            arrays = {}
            if batch_records:
                all_keys = set()
                for record in batch_records:
                    all_keys.update(record.keys())
                for key in all_keys:
                    values = [r.get(key) for r in batch_records]
                    arrays[key] = pa.array(values)
                batches.append(pa.record_batch(arrays))
        return batches

    def to_pyarrow_table(self) -> "pa.Table":
        """转换为 PyArrow Table

        Returns:
            PyArrow Table 对象
        """
        import pyarrow as pa

        return pa.Table.from_batches(self.batches)

    def to_pandas(self) -> "pd.DataFrame":
        """转换为 Pandas DataFrame

        Returns:
            Pandas DataFrame 对象
        """
        return self.to_pyarrow_table().to_pandas()

    @classmethod
    def from_pandas(
        cls,
        df: "pd.DataFrame",
        schema: UniversalDatasetSchema,
        data_path: Optional[Path] = None,
    ) -> "UniversalDataset":
        """从 Pandas DataFrame 创建

        Args:
            df: Pandas DataFrame
            schema: 数据集 Schema
            data_path: 数据路径（可选）

        Returns:
            UniversalDataset 对象
        """
        table = pa.Table.from_pandas(df)
        return cls.from_pyarrow_table(table, schema, data_path)

    @classmethod
    def from_pyarrow_table(
        cls,
        table: "pa.Table",
        schema: UniversalDatasetSchema,
        data_path: Optional[Path] = None,
    ) -> "UniversalDataset":
        """从 PyArrow Table 创建

        Args:
            table: PyArrow Table
            schema: 数据集 Schema
            data_path: 数据路径（可选）

        Returns:
            UniversalDataset 对象
        """
        return cls(schema=schema, data_path=data_path)

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "schema": self.schema.model_dump(),
            "data_path": str(self.data_path) if self.data_path else None,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "UniversalDataset":
        """从字典创建"""
        schema = UniversalDatasetSchema(**data["schema"])
        data_path = Path(data["data_path"]) if data.get("data_path") else None
        return cls(schema=schema, data_path=data_path)

    def to_coco_dict(self) -> Dict[str, Any]:
        """转换为 COCO 格式字典"""
        return self.schema.to_coco_dict()

    def validate(self) -> List[str]:
        """验证数据一致性

        Returns:
            错误列表
        """
        return self.schema.validate_consistency()

    def __repr__(self) -> str:
        """字符串表示"""
        return (
            f"<UniversalDataset("
            f"images={self.num_images}, "
            f"annotations={self.num_annotations}, "
            f"categories={self.num_categories})>"
        )


def create_empty_dataset(name: str = "empty") -> UniversalDataset:
    """创建空数据集

    Args:
        name: 数据集名称

    Returns:
        空数据集
    """
    metadata = DatasetMetadata(name=name, version="1.0")
    schema = UniversalDatasetSchema(metadata=metadata)
    return UniversalDataset(schema=schema)
