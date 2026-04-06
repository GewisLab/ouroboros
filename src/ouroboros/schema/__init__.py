"""schema 包初始化"""

from ouroboros.schema.annotation import (
    BoundingBox,
    Annotation,
    Category,
    Image,
    RLE,
    Keypoint,
)
from ouroboros.schema.dataset import (
    DatasetMetadata,
    UniversalDatasetSchema,
)

__all__ = [
    "BoundingBox",
    "Annotation",
    "Category",
    "Image",
    "RLE",
    "Keypoint",
    "DatasetMetadata",
    "UniversalDatasetSchema",
]
