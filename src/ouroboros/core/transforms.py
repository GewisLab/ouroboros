"""
Data transformations for Ouroboros.

Provides transformation functions for annotations including:
- Coordinate transformations
- Format conversions
- Data augmentation helpers
"""

from typing import Dict, Any, List, Optional, Callable, Tuple
import math


def xywh_to_xyxy(bbox: List[float]) -> List[float]:
    """Convert bounding box from [x, y, w, h] to [x1, y1, x2, y2].

    Args:
        bbox: [x, y, width, height]

    Returns:
        [x_min, y_min, x_max, y_max]
    """
    x, y, w, h = bbox
    return [x, y, x + w, y + h]


def xyxy_to_xywh(bbox: List[float]) -> List[float]:
    """Convert bounding box from [x1, y1, x2, y2] to [x, y, w, h].

    Args:
        bbox: [x_min, y_min, x_max, y_max]

    Returns:
        [x, y, width, height]
    """
    x1, y1, x2, y2 = bbox
    return [x1, y1, x2 - x1, y2 - y1]


def cxcywh_to_xyxy(bbox: List[float]) -> List[float]:
    """Convert bounding box from [cx, cy, w, h] to [x1, y1, x2, y2].

    Args:
        bbox: [center_x, center_y, width, height]

    Returns:
        [x_min, y_min, x_max, y_max]
    """
    cx, cy, w, h = bbox
    return [cx - w/2, cy - h/2, cx + w/2, cy + h/2]


def xyxy_to_cxcywh(bbox: List[float]) -> List[float]:
    """Convert bounding box from [x1, y1, x2, y2] to [cx, cy, w, h].

    Args:
        bbox: [x_min, y_min, x_max, y_max]

    Returns:
        [center_x, center_y, width, height]
    """
    x1, y1, x2, y2 = bbox
    return [(x1 + x2)/2, (y1 + y2)/2, x2 - x1, y2 - y1]


def normalize_bbox(
    bbox: List[float],
    img_width: int,
    img_height: int,
    src_format: str = "xywh"
) -> List[float]:
    """Normalize bounding box to [0, 1] range.

    Args:
        bbox: bounding box in original coordinates
        img_width: image width
        img_height: image height
        src_format: source format ('xywh', 'xyxy', 'cxcywh')

    Returns:
        normalized bounding box
    """
    if src_format == "xywh":
        x, y, w, h = bbox
        return [x / img_width, y / img_height, w / img_width, h / img_height]
    elif src_format == "xyxy":
        x1, y1, x2, y2 = bbox
        return [x1 / img_width, y1 / img_height, x2 / img_width, y2 / img_height]
    elif src_format == "cxcywh":
        cx, cy, w, h = bbox
        return [cx / img_width, cy / img_height, w / img_width, h / img_height]
    return bbox


def denormalize_bbox(
    bbox: List[float],
    img_width: int,
    img_height: int,
    dst_format: str = "xywh"
) -> List[float]:
    """Denormalize bounding box from [0, 1] range to pixel coordinates.

    Args:
        bbox: normalized bounding box
        img_width: image width
        img_height: image height
        dst_format: destination format ('xywh', 'xyxy', 'cxcywh')

    Returns:
        bounding box in pixel coordinates
    """
    if dst_format == "xywh":
        x, y, w, h = bbox
        return [x * img_width, y * img_height, w * img_width, h * img_height]
    elif dst_format == "xyxy":
        x1, y1, x2, y2 = bbox
        return [x1 * img_width, y1 * img_height, x2 * img_width, y2 * img_height]
    elif dst_format == "cxcywh":
        cx, cy, w, h = bbox
        return [cx * img_width, cy * img_height, w * img_width, h * img_height]
    return bbox


def clip_bbox(
    bbox: List[float],
    img_width: int,
    img_height: int,
    format: str = "xywh"
) -> List[float]:
    """Clip bounding box to image boundaries.

    Args:
        bbox: bounding box
        img_width: image width
        img_height: image height
        format: bbox format

    Returns:
        clipped bounding box
    """
    if format == "xywh":
        x, y, w, h = bbox
        x = max(0, min(x, img_width - w))
        y = max(0, min(y, img_height - h))
        w = min(w, img_width - x)
        h = min(h, img_height - y)
        return [x, y, w, h]
    elif format == "xyxy":
        x1, y1, x2, y2 = bbox
        x1 = max(0, min(x1, img_width))
        y1 = max(0, min(y1, img_height))
        x2 = max(0, min(x2, img_width))
        y2 = max(0, min(y2, img_height))
        return [x1, y1, x2, y2]
    return bbox


def filter_small_boxes(
    annotations: List[Dict[str, Any]],
    min_area: float = 1.0,
    img_width: Optional[int] = None,
    img_height: Optional[int] = None,
) -> List[Dict[str, Any]]:
    """Filter out boxes smaller than minimum area.

    Args:
        annotations: list of annotation dictionaries
        min_area: minimum area threshold
        img_width: image width (required if bbox is normalized)
        img_height: image height (required if bbox is normalized)

    Returns:
        filtered annotations
    """
    filtered = []
    for ann in annotations:
        if 'bounding_box' in ann and ann['bounding_box']:
            bbox = ann['bounding_box']
            if len(bbox) == 4:
                x, y, w, h = bbox
                if img_width and img_height:
                    if all(0 <= b <= 1 for b in bbox):
                        w = w * img_width
                        h = h * img_height
                area = w * h
                if area >= min_area:
                    filtered.append(ann)
        else:
            filtered.append(ann)
    return filtered


def remap_category_ids(
    annotations: List[Dict[str, Any]],
    id_mapping: Dict[int, int]
) -> List[Dict[str, Any]]:
    """Remap category IDs in annotations.

    Args:
        annotations: list of annotation dictionaries
        id_mapping: mapping from old IDs to new IDs

    Returns:
        annotations with remapped IDs
    """
    for ann in annotations:
        if 'category_id' in ann and ann['category_id'] in id_mapping:
            ann['category_id'] = id_mapping[ann['category_id']]
    return annotations


def transform_bbox(
    bbox: List[float],
    transform_fn: Callable[[float, float], Tuple[float, float]],
    format: str = "xywh"
) -> List[float]:
    """Apply a transformation function to bbox coordinates.

    Args:
        bbox: bounding box
        transform_fn: function that takes (x, y) and returns (x', y')
        format: bbox format

    Returns:
        transformed bounding box
    """
    if format == "xywh":
        x, y, w, h = bbox
        x1, y1 = transform_fn(x, y)
        x2, y2 = transform_fn(x + w, y + h)
        return [x1, y1, x2 - x1, y2 - y1]
    elif format == "xyxy":
        x1, y1, x2, y2 = bbox
        nx1, ny1 = transform_fn(x1, y1)
        nx2, ny2 = transform_fn(x2, y2)
        return [nx1, ny1, nx2, ny2]
    return bbox


def rotate_bbox(
    bbox: List[float],
    angle: float,
    img_width: int,
    img_height: int,
    format: str = "xywh"
) -> List[float]:
    """Rotate bounding box around image center.

    Args:
        bbox: bounding box
        angle: rotation angle in degrees (clockwise positive)
        img_width: image width
        img_height: image height
        format: bbox format

    Returns:
        rotated bounding box
    """
    cx, cy = img_width / 2, img_height / 2
    angle_rad = math.radians(angle)

    cos_a = math.cos(angle_rad)
    sin_a = math.sin(angle_rad)

    def rotate_point(x, y):
        x -= cx
        y -= cy
        xr = x * cos_a - y * sin_a + cx
        yr = x * sin_a + y * cos_a + cy
        return xr, yr

    return transform_bbox(bbox, rotate_point, format)


def scale_bbox(
    bbox: List[float],
    scale: float,
    format: str = "xywh"
) -> List[float]:
    """Scale bounding box from center.

    Args:
        bbox: bounding box
        scale: scale factor
        format: bbox format

    Returns:
        scaled bounding box
    """
    if format == "xywh":
        x, y, w, h = bbox
        cx, cy = x + w/2, y + h/2
        new_w = w * scale
        new_h = h * scale
        return [cx - new_w/2, cy - new_h/2, new_w, new_h]
    elif format == "xyxy":
        x1, y1, x2, y2 = bbox
        cx = (x1 + x2) / 2
        cy = (y1 + y2) / 2
        w = x2 - x1
        h = y2 - y1
        new_w = w * scale
        new_h = h * scale
        return [cx - new_w/2, cy - new_h/2, cx + new_w/2, cy + new_h/2]
    return bbox


def flip_bbox_horizontal(
    bbox: List[float],
    img_width: int,
    format: str = "xywh"
) -> List[float]:
    """Flip bounding box horizontally.

    Args:
        bbox: bounding box
        img_width: image width
        format: bbox format

    Returns:
        horizontally flipped bounding box
    """
    def flip(x, y):
        return img_width - x, y

    return transform_bbox(bbox, flip, format)


def flip_bbox_vertical(
    bbox: List[float],
    img_height: int,
    format: str = "xywh"
) -> List[float]:
    """Flip bounding box vertically.

    Args:
        bbox: bounding box
        img_height: image height
        format: bbox format

    Returns:
        vertically flipped bounding box
    """
    def flip(x, y):
        return x, img_height - y

    return transform_bbox(bbox, flip, format)


def compute_iou(
    bbox1: List[float],
    bbox2: List[float],
    img_width: int = 1,
    img_height: int = 1,
    format: str = "xywh"
) -> float:
    """Compute Intersection over Union between two bounding boxes.

    Args:
        bbox1: first bounding box
        bbox2: second bounding box
        img_width: image width (for normalization)
        img_height: image height (for normalization)
        format: bbox format

    Returns:
        IoU value in [0, 1]
    """
    if format == "xywh":
        x1, y1, w1, h1 = bbox1
        x2, y2, w2, h2 = bbox2
        x1_min, y1_min = x1, y1
        x1_max, y1_max = x1 + w1, y1 + h1
        x2_min, y2_min = x2, y2
        x2_max, y2_max = x2 + w2, y2 + h2
    elif format == "xyxy":
        x1_min, y1_min, x1_max, y1_max = bbox1
        x2_min, y2_min, x2_max, y2_max = bbox2
    else:
        return 0.0

    xi_min = max(x1_min, x2_min)
    yi_min = max(y1_min, y2_min)
    xi_max = min(x1_max, x2_max)
    yi_max = min(y1_max, y2_max)

    inter_w = max(0, xi_max - xi_min)
    inter_h = max(0, yi_max - yi_min)
    inter_area = inter_w * inter_h

    bbox1_area = (x1_max - x1_min) * (y1_max - y1_min)
    bbox2_area = (x2_max - x2_min) * (y2_max - y2_min)
    union_area = bbox1_area + bbox2_area - inter_area

    return inter_area / union_area if union_area > 0 else 0.0


class CoordinateTransformer:
    """Transformer for converting between coordinate systems.

    Supports converting between:
    - Pixel coordinates (absolute)
    - Normalized coordinates [0, 1]
    - Various bbox formats (xywh, xyxy, cxcywh)
    """

    def __init__(
        self,
        img_width: int,
        img_height: int,
        src_format: str = "xywh",
        dst_format: str = "xywh",
        normalize: bool = False,
    ):
        """Initialize coordinate transformer.

        Args:
            img_width: image width
            img_height: image height
            src_format: source bbox format
            dst_format: destination bbox format
            normalize: whether to normalize output to [0, 1]
        """
        self.img_width = img_width
        self.img_height = img_height
        self.src_format = src_format
        self.dst_format = dst_format
        self.normalize = normalize

    def transform(self, bbox: List[float]) -> List[float]:
        """Transform a bounding box.

        Args:
            bbox: bounding box in source format

        Returns:
            bounding box in destination format
        """
        result = bbox

        if self.src_format == "xyxy" and self.dst_format == "xywh":
            result = xyxy_to_xywh(bbox)
        elif self.src_format == "xywh" and self.dst_format == "xyxy":
            result = xywh_to_xyxy(bbox)
        elif self.src_format == "cxcywh" and self.dst_format == "xywh":
            cx, cy, w, h = bbox
            result = [cx - w/2, cy - h/2, w, h]
        elif self.src_format == "xywh" and self.dst_format == "cxcywh":
            x, y, w, h = bbox
            result = [x + w/2, y + h/2, w, h]

        if self.normalize:
            result = normalize_bbox(result, self.img_width, self.img_height, self.dst_format)

        return result

    def transform_point(self, x: float, y: float) -> Tuple[float, float]:
        """Transform a point.

        Args:
            x: x coordinate
            y: y coordinate

        Returns:
            transformed (x, y)
        """
        if self.normalize:
            return x / self.img_width, y / self.img_height
        return x, y
