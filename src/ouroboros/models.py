"""Core data models for annotation formats."""

from typing import Optional
from pydantic import BaseModel, Field


class BBox(BaseModel):
    """Bounding box in various coordinate systems."""

    x: float
    y: float
    width: float
    height: float

    model_config = {"frozen": True}


class Category(BaseModel):
    """Category/class information."""

    id: int
    name: str
    supercategory: Optional[str] = None

    model_config = {"frozen": True}


class ImageInfo(BaseModel):
    """Image metadata."""

    id: int
    file_name: str
    width: int
    height: int


class Annotation(BaseModel):
    """Single annotation instance."""

    id: int
    image_id: int
    category_id: int
    bbox: BBox
    area: float = Field(default=0.0)
    is_crowd: bool = False

    model_config = {"frozen": True}
