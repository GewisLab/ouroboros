"""
SIMD vectorized operations for high-performance numerical computations.

Provides:
- NumPy vectorized operations
- Optional CuPy GPU acceleration
- Batch processing with SIMD instructions
"""

from typing import Dict, Any, List, Optional, Callable, Union, Tuple
from pathlib import Path
import numpy as np
from dataclasses import dataclass


def _check_cupy():
    """Check if CuPy is available for GPU acceleration."""
    try:
        import cupy as cp
        return cp
    except ImportError:
        return None


@dataclass
class VectorizedBBox:
    """Vectorized bounding box representation."""
    x: np.ndarray
    y: np.ndarray
    w: np.ndarray
    h: np.ndarray


class SIMDProcessor:
    """SIMD vectorized processor using NumPy/CuPy.

    Provides high-performance numerical operations with automatic
    GPU acceleration when available.

    Usage:
        processor = SIMDProcessor()
        processor.normalize_bboxes(x, y, w, h, width, height)
        processor.filter_by_area(x, y, w, h, min_area=100)
    """

    def __init__(self, use_gpu: bool = False):
        """Initialize SIMD processor.

        Args:
            use_gpu: Whether to use GPU acceleration if available
        """
        self._cupy = _check_cupy()
        self._use_gpu = use_gpu and self._cupy is not None
        self._xp = self._cupy if self._use_gpu else np

    @property
    def xp(self):
        """Get the array module (numpy or cupy)."""
        return self._xp

    def normalize_bboxes(
        self,
        x: np.ndarray,
        y: np.ndarray,
        w: np.ndarray,
        h: np.ndarray,
        width: Union[np.ndarray, float],
        height: Union[np.ndarray, float],
    ) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        """Normalize bounding boxes to [0, 1] range.

        Uses SIMD vectorized operations for high performance.

        Args:
            x: X coordinates
            y: Y coordinates
            w: Widths
            h: Heights
            width: Image width (scalar or array)
            height: Image height (scalar or array)

        Returns:
            Tuple of (x_norm, y_norm, w_norm, h_norm)
        """
        x_norm = self.xp.divide(x, width, out=self.xp.zeros_like(x, dtype=np.float32))
        y_norm = self.xp.divide(y, height, out=self.xp.zeros_like(y, dtype=np.float32))
        w_norm = self.xp.divide(w, width, out=self.xp.zeros_like(w, dtype=np.float32))
        h_norm = self.xp.divide(h, height, out=self.xp.zeros_like(h, dtype=np.float32))

        return x_norm, y_norm, w_norm, h_norm

    def denormalize_bboxes(
        self,
        x: np.ndarray,
        y: np.ndarray,
        w: np.ndarray,
        h: np.ndarray,
        width: Union[np.ndarray, float],
        height: Union[np.ndarray, float],
    ) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        """Denormalize bounding boxes from [0, 1] to pixel coordinates.

        Args:
            x: Normalized X coordinates
            y: Normalized Y coordinates
            w: Normalized widths
            h: Normalized heights
            width: Image width
            height: Image height

        Returns:
            Tuple of (x_pixel, y_pixel, w_pixel, h_pixel)
        """
        x_pixel = self.xp.multiply(x, width, out=self.xp.zeros_like(x, dtype=np.float32))
        y_pixel = self.xp.multiply(y, height, out=self.xp.zeros_like(y, dtype=np.float32))
        w_pixel = self.xp.multiply(w, width, out=self.xp.zeros_like(w, dtype=np.float32))
        h_pixel = self.xp.multiply(h, height, out=self.xp.zeros_like(h, dtype=np.float32))

        return x_pixel, y_pixel, w_pixel, h_pixel

    def compute_area(
        self,
        w: np.ndarray,
        h: np.ndarray,
    ) -> np.ndarray:
        """Compute bounding box areas.

        Args:
            w: Widths
            h: Heights

        Returns:
            Area array
        """
        return self.xp.multiply(w, h)

    def filter_by_area(
        self,
        x: np.ndarray,
        y: np.ndarray,
        w: np.ndarray,
        h: np.ndarray,
        min_area: float = 0,
        max_area: Optional[float] = None,
        return_indices: bool = True,
    ) -> Union[Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray], np.ndarray]:
        """Filter bounding boxes by area.

        Args:
            x: X coordinates
            y: Y coordinates
            w: Widths
            h: Heights
            min_area: Minimum area threshold
            max_area: Maximum area threshold (None for no limit)
            return_indices: If True, return indices instead of coordinates

        Returns:
            Filtered coordinates or indices
        """
        area = self.compute_area(w, h)

        if max_area is not None:
            mask = (area >= min_area) & (area <= max_area)
        else:
            mask = area >= min_area

        if return_indices:
            return self.xp.where(mask)[0]
        else:
            return (
                self.xp.compress(mask, x),
                self.xp.compress(mask, y),
                self.xp.compress(mask, w),
                self.xp.compress(mask, h),
            )

    def filter_by_iou(
        self,
        x1: np.ndarray,
        y1: np.ndarray,
        w1: np.ndarray,
        h1: np.ndarray,
        x2: np.ndarray,
        y2: np.ndarray,
        w2: np.ndarray,
        h2: np.ndarray,
        iou_threshold: float = 0.5,
    ) -> np.ndarray:
        """Filter boxes by IoU threshold (Non-Maximum Suppression).

        Args:
            x1, y1, w1, h1: First set of boxes
            x2, y2, w2, h2: Second set of boxes
            iou_threshold: IoU threshold for suppression

        Returns:
            Boolean mask of boxes to keep
        """
        x1_max = x1 + w1
        y1_max = y1 + h1
        x2_max = x2 + w2
        y2_max = y2 + h2

        inter_x_max = self.xp.minimum(x1_max, x2_max)
        inter_y_max = self.xp.minimum(y1_max, y2_max)
        inter_x_min = self.xp.maximum(x1, x2)
        inter_y_min = self.xp.maximum(y1, y2)

        inter_w = self.xp.maximum(0, inter_x_max - inter_x_min)
        inter_h = self.xp.maximum(0, inter_y_max - inter_y_min)
        inter_area = inter_w * inter_h

        area1 = w1 * h1
        area2 = w2 * h2
        union_area = area1 + area2 - inter_area

        iou = inter_area / self.xp.maximum(union_area, 1e-6)

        return iou >= iou_threshold

    def batch_compute_iou(
        self,
        boxes1: np.ndarray,
        boxes2: np.ndarray,
    ) -> np.ndarray:
        """Compute IoU matrix between two sets of boxes.

        Args:
            boxes1: Array of shape (N, 4) with [x, y, w, h]
            boxes2: Array of shape (M, 4) with [x, y, w, h]

        Returns:
            IoU matrix of shape (N, M)
        """
        x1 = boxes1[:, 0:1]
        y1 = boxes1[:, 1:2]
        w1 = boxes1[:, 2:3]
        h1 = boxes1[:, 3:4]

        x2 = boxes2[:, 0:1].T
        y2 = boxes2[:, 1:2].T
        w2 = boxes2[:, 2:3].T
        h2 = boxes2[:, 3:4].T

        x1_max = x1 + w1
        y1_max = y1 + h1
        x2_max = x2 + w2
        y2_max = y2 + h2

        inter_x_max = self.xp.minimum(x1_max, x2_max)
        inter_y_max = self.xp.minimum(y1_max, y2_max)
        inter_x_min = self.xp.maximum(x1, x2)
        inter_y_min = self.xp.maximum(y1, y2)

        inter_w = self.xp.maximum(0, inter_x_max - inter_x_min)
        inter_h = self.xp.maximum(0, inter_y_max - inter_y_min)
        inter_area = inter_w * inter_h

        area1 = w1 * h1
        area2 = w2 * h2
        union_area = area1 + area2.T - inter_area

        iou = inter_area / self.xp.maximum(union_area, 1e-6)

        return iou

    def nms(
        self,
        x: np.ndarray,
        y: np.ndarray,
        w: np.ndarray,
        h: np.ndarray,
        scores: np.ndarray,
        iou_threshold: float = 0.5,
    ) -> np.ndarray:
        """Non-Maximum Suppression.

        Args:
            x, y, w, h: Box coordinates
            scores: Confidence scores
            iou_threshold: IoU threshold

        Returns:
            Indices of boxes to keep
        """
        order = self.xp.argsort(scores)[::-1]

        keep = []
        while len(order) > 0:
            i = order[0]
            keep.append(i)

            if len(order) == 1:
                break

            x1 = x[order[1:]]
            y1 = y[order[1:]]
            w1 = w[order[1:]]
            h1 = h[order[1:]]

            iou = self.batch_compute_iou(
                self.xp.array([[x[i], y[i], w[i], h[i]]]),
                self.xp.column_stack([x1, y1, w1, h1]),
            )[0]

            mask = iou <= iou_threshold
            order = order[1:][mask]

        return self.xp.array(keep)


class VectorizedTransform:
    """Vectorized transformations for batch processing.

    Usage:
        transform = VectorizedTransform()
        transform.set_bboxes(x, y, w, h)
        transform.normalize(width=1920, height=1080)
        transform.clip()
    """

    def __init__(self, use_gpu: bool = False):
        """Initialize vectorized transform."""
        self._processor = SIMDProcessor(use_gpu=use_gpu)
        self._x: Optional[np.ndarray] = None
        self._y: Optional[np.ndarray] = None
        self._w: Optional[np.ndarray] = None
        self._h: Optional[np.ndarray] = None

    def set_bboxes(
        self,
        x: Union[List[float], np.ndarray],
        y: Union[List[float], np.ndarray],
        w: Union[List[float], np.ndarray],
        h: Union[List[float], np.ndarray],
    ) -> 'VectorizedTransform':
        """Set bounding box coordinates.

        Args:
            x, y, w, h: Bounding box arrays

        Returns:
            self for chaining
        """
        self._x = self._processor.xp.asarray(x, dtype=np.float32)
        self._y = self._processor.xp.asarray(y, dtype=np.float32)
        self._w = self._processor.xp.asarray(w, dtype=np.float32)
        self._h = self._processor.xp.asarray(h, dtype=np.float32)
        return self

    def normalize(
        self,
        width: float,
        height: float,
    ) -> 'VectorizedTransform':
        """Normalize bounding boxes.

        Args:
            width: Image width
            height: Image height

        Returns:
            self for chaining
        """
        self._x, self._y, self._w, self._h = self._processor.normalize_bboxes(
            self._x, self._y, self._w, self._h, width, height
        )
        return self

    def clip(
        self,
        min_val: float = 0.0,
        max_val: float = 1.0,
    ) -> 'VectorizedTransform':
        """Clip coordinates to range.

        Args:
            min_val: Minimum value
            max_val: Maximum value

        Returns:
            self for chaining
        """
        self._x = self._processor.xp.clip(self._x, min_val, max_val)
        self._y = self._processor.xp.clip(self._y, min_val, max_val)
        self._w = self._processor.xp.clip(self._w, 0, max_val)
        self._h = self._processor.xp.clip(self._h, 0, max_val)
        return self

    def scale(
        self,
        scale_x: float,
        scale_y: float,
    ) -> 'VectorizedTransform':
        """Scale coordinates.

        Args:
            scale_x: X scale factor
            scale_y: Y scale factor

        Returns:
            self for chaining
        """
        self._x = self._processor.xp.multiply(self._x, scale_x)
        self._y = self._processor.xp.multiply(self._y, scale_y)
        return self

    def translate(
        self,
        dx: float,
        dy: float,
    ) -> 'VectorizedTransform':
        """Translate coordinates.

        Args:
            dx: X offset
            dy: Y offset

        Returns:
            self for chaining
        """
        self._x = self._processor.xp.add(self._x, dx)
        self._y = self._processor.xp.add(self._y, dy)
        return self

    def filter_area(
        self,
        min_area: float = 0,
        max_area: Optional[float] = None,
    ) -> 'VectorizedTransform':
        """Filter by area in-place.

        Args:
            min_area: Minimum area
            max_area: Maximum area (None for no limit)

        Returns:
            self for chaining
        """
        indices = self._processor.filter_by_area(
            self._x, self._y, self._w, self._h,
            min_area, max_area, return_indices=True
        )

        self._x = self._x[indices]
        self._y = self._y[indices]
        self._w = self._w[indices]
        self._h = self._h[indices]

        return self

    def to_list(self) -> Tuple[List[float], List[float], List[float], List[float]]:
        """Convert back to lists.

        Returns:
            Tuple of (x, y, w, h) lists
        """
        xp = self._processor.xp
        if xp != np:
            return (
                xp.asnumpy(self._x).tolist(),
                xp.asnumpy(self._y).tolist(),
                xp.asnumpy(self._w).tolist(),
                xp.asnumpy(self._h).tolist(),
            )
        return (
            self._x.tolist(),
            self._y.tolist(),
            self._w.tolist(),
            self._h.tolist(),
        )

    def to_numpy(self) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        """Convert back to numpy arrays.

        Returns:
            Tuple of (x, y, w, h) arrays
        """
        xp = self._processor.xp
        if xp != np:
            return (
                xp.asnumpy(self._x),
                xp.asnumpy(self._y),
                xp.asnumpy(self._w),
                xp.asnumpy(self._h),
            )
        return self._x, self._y, self._w, self._h


def batch_normalize_bboxes(
    records: List[Dict[str, Any]],
    x_key: str = "bbox_x",
    y_key: str = "bbox_y",
    w_key: str = "bbox_w",
    h_key: str = "bbox_h",
    width_key: str = "width",
    height_key: str = "height",
    use_gpu: bool = False,
) -> List[Dict[str, Any]]:
    """Batch normalize bounding boxes using SIMD.

    Args:
        records: List of record dicts
        x_key, y_key, w_key, h_key: Bbox key names
        width_key, height_key: Image dimension key names
        use_gpu: Whether to use GPU acceleration

    Returns:
        List of records with normalized bboxes
    """
    if not records:
        return records

    processor = SIMDProcessor(use_gpu=use_gpu)

    x = np.array([r.get(x_key, 0) for r in records], dtype=np.float32)
    y = np.array([r.get(y_key, 0) for r in records], dtype=np.float32)
    w = np.array([r.get(w_key, 0) for r in records], dtype=np.float32)
    h = np.array([r.get(h_key, 0) for r in records], dtype=np.float32)

    widths = np.array([r.get(width_key, 1) for r in records], dtype=np.float32)
    heights = np.array([r.get(height_key, 1) for r in records], dtype=np.float32)

    x_norm, y_norm, w_norm, h_norm = processor.normalize_bboxes(
        x, y, w, h, widths, heights
    )

    result = []
    for i, record in enumerate(records):
        new_record = record.copy()
        new_record[f"{x_key}_norm"] = float(x_norm[i])
        new_record[f"{y_key}_norm"] = float(y_norm[i])
        new_record[f"{w_key}_norm"] = float(w_norm[i])
        new_record[f"{h_key}_norm"] = float(h_norm[i])
        result.append(new_record)

    return result
