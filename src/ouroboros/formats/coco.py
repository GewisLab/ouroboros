"""
COCO format adapter for Ouroboros.
"""

import json
import os
from pathlib import Path
from typing import Dict, Any, List, Iterator, Optional

from ouroboros.core.adapter import ReaderBase, WriterBase, BatchWriterBase
from ouroboros.core.labels import Detection, Detections, Classification, BBox


class COCOReader(ReaderBase):
    """Reader for COCO format annotations.

    Supports both COCO detection and classification formats.
    """

    @property
    def format_name(self) -> str:
        return "coco"

    def _load_coco_annotations(self) -> Dict[str, Any]:
        """Load COCO annotations from JSON file."""
        with open(self.path, 'r', encoding='utf-8') as f:
            return json.load(f)

    def read_stream(self) -> Iterator[Dict[str, Any]]:
        """Read COCO annotations as a stream of samples.

        Yields:
            Dictionary with image info and annotations
        """
        data = self._load_coco_annotations()

        images = {img['id']: img for img in data.get('images', [])}
        categories = {cat['id']: cat for cat in data.get('categories', [])}
        annotations_by_image = {}

        for ann in data.get('annotations', []):
            image_id = ann['image_id']
            if image_id not in annotations_by_image:
                annotations_by_image[image_id] = []
            annotations_by_image[image_id].append(ann)

        for image_id, image_info in images.items():
            sample = {
                'id': image_id,
                'file_name': image_info['file_name'],
                'width': image_info.get('width'),
                'height': image_info.get('height'),
                'annotations': [],
            }

            if image_id in annotations_by_image:
                for ann in annotations_by_image[image_id]:
                    detection = Detection(
                        id=ann.get('id'),
                        label=categories.get(ann['category_id'], {}).get('name', 'unknown'),
                        category_id=ann['category_id'],
                        bounding_box=ann.get('bbox'),
                        area=ann.get('area'),
                        is_crowd=bool(ann.get('iscrowd', 0)),
                        confidence=ann.get('score'),
                    )
                    sample['annotations'].append(detection)

            yield sample


class COCOWriter(BatchWriterBase):
    """Writer for COCO format annotations.

    Supports COCO detection format with bounding boxes and segments.
    """

    def __init__(
        self,
        path: str,
        categories: List[Dict[str, Any]],
        image_info: Optional[List[Dict[str, Any]]] = None,
        **options
    ):
        """Initialize COCO writer.

        Args:
            path: output JSON file path
            categories: list of category dictionaries with 'id' and 'name'
            image_info: optional list of image info dictionaries
            **options: additional options
        """
        super().__init__(path, **options)
        self.categories = categories
        self.image_info = image_info or []
        self._images: List[Dict[str, Any]] = []
        self._annotations: List[Dict[str, Any]] = []
        self._annotation_id = 1

    def write_batch(self, batch: List[Dict[str, Any]]) -> None:
        """Write a batch of samples as COCO annotations.

        Args:
            batch: list of sample dictionaries
        """
        for sample in batch:
            image_id = sample.get('id', len(self._images) + 1)

            image_entry = {
                'id': image_id,
                'file_name': sample.get('file_name', f'image_{image_id}.jpg'),
                'width': sample.get('width', 0),
                'height': sample.get('height', 0),
            }
            self._images.append(image_entry)

            for ann in sample.get('annotations', []):
                if isinstance(ann, Detection):
                    bbox = ann.bounding_box
                    if bbox and len(bbox) == 4:
                        x, y, w, h = bbox
                        area = h * w
                    else:
                        x, y, w, h = 0, 0, 0, 0
                        area = 0

                    ann_entry = {
                        'id': self._annotation_id,
                        'image_id': image_id,
                        'category_id': ann.category_id or 0,
                        'bbox': [x, y, w, h],
                        'area': area,
                        'iscrowd': int(ann.is_crowd),
                        'segmentation': [],
                    }
                    self._annotations.append(ann_entry)
                    self._annotation_id += 1

    def close(self) -> None:
        """Finalize and write the COCO JSON file."""
        output = {
            'images': self._images,
            'annotations': self._annotations,
            'categories': self.categories,
        }

        os.makedirs(os.path.dirname(self.path) or '.', exist_ok=True)
        with open(self.path, 'w', encoding='utf-8') as f:
            json.dump(output, f, indent=2, ensure_ascii=False)


class COCODetectionWriter(COCOWriter):
    """Specialized COCO writer for detection tasks."""

    def __init__(
        self,
        path: str,
        categories: List[Dict[str, Any]],
        **options
    ):
        super().__init__(path, categories, **options)
        self._detection_id = 0

    def write_detection(self, detection: Detection, image_id: int) -> Dict[str, Any]:
        """Convert a Detection to COCO annotation dict."""
        self._detection_id += 1
        bbox = detection.bounding_box or [0, 0, 0, 0]
        x, y, w, h = bbox

        return {
            'id': self._detection_id,
            'image_id': image_id,
            'category_id': detection.category_id or 0,
            'bbox': [float(x), float(y), float(w), float(h)],
            'area': float(w * h),
            'iscrowd': int(detection.is_crowd),
            'segmentation': [],
        }
