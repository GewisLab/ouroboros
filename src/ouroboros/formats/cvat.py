"""
CVAT format adapter for Ouroboros.
"""

import os
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, Any, List, Iterator, Optional

from ouroboros.core.adapter import ReaderBase, WriterBase
from ouroboros.core.labels import Detection, Polyline


class CVATReader(ReaderBase):
    """Reader for CVAT annotation format (XML).

    CVAT format uses XML files with annotations stored in boxes and polygons.
    Supports both CVAT for images and CVAT for video formats.
    """

    @property
    def format_name(self) -> str:
        return "cvat"

    def _detect_variant(self) -> str:
        """Detect CVAT variant (for images or video)."""
        tree = ET.parse(self.path)
        root = tree.getroot()

        if root.find('.//box') is not None or root.find('.//polygon') is not None:
            return "boxes_and_polygons"

        if root.find('.//track') is not None:
            return "tracks"

        return "boxes_and_polygons"

    def read_stream(self) -> Iterator[Dict[str, Any]]:
        """Read CVAT annotations as a stream of samples.

        Yields:
            Dictionary with image info and annotations
        """
        tree = ET.parse(self.path)
        root = tree.getroot()
        meta = root.find('meta')

        label_names = []
        if meta is not None:
            labels_elem = meta.find('labels')
            if labels_elem is not None:
                for label in labels_elem:
                    name_elem = label.find('name')
                    if name_elem is not None:
                        label_names.append(name_elem.text)

        instance_counter = 0

        for image_id, image in enumerate(root.findall('.//image')):
            sample = {
                'id': image_id,
                'file_name': image.get('name'),
                'width': int(image.get('width', 0)),
                'height': int(image.get('height', 0)),
                'annotations': [],
            }

            for box in image.findall('box'):
                xtl = float(box.get('xtl', 0))
                ytl = float(box.get('ytl', 0))
                xbr = float(box.get('xbr', 0))
                ybr = float(box.get('ybr', 0))

                x = xtl
                y = ytl
                w = xbr - xtl
                h = ybr - ytl

                label = box.get('label', 'unknown')
                if label not in label_names:
                    label_names.append(label)

                category_id = label_names.index(label) + 1 if label in label_names else 0

                detection = Detection(
                    id=instance_counter,
                    label=label,
                    category_id=category_id,
                    bounding_box=[x, y, w, h],
                    area=(xbr - xtl) * (ybr - ytl),
                    is_crowd=False,
                )
                sample['annotations'].append(detection)
                instance_counter += 1

            for polygon in image.findall('polygon'):
                points_str = polygon.get('points', '')
                label = polygon.get('label', 'unknown')
                if label not in label_names:
                    label_names.append(label)

                category_id = label_names.index(label) + 1 if label in label_names else 0

                points = []
                if points_str:
                    for point in points_str.split(';'):
                        x, y = point.split(',')
                        points.append([float(x), float(y)])

                polyline = Polyline(
                    id=instance_counter,
                    label=label,
                    points=[points],
                    closed=True,
                    filled=True,
                    confidence=None,
                )
                sample['annotations'].append(polyline)
                instance_counter += 1

            yield sample


class CVATWriter(WriterBase):
    """Writer for CVAT annotation format (XML).

    CVAT format uses XML files with annotations stored in boxes and polygons.
    """

    def __init__(
        self,
        path: str,
        labels: Optional[List[str]] = None,
        **options
    ):
        """Initialize CVAT writer.

        Args:
            path: output XML file path
            labels: list of label names
            **options: additional options
        """
        super().__init__(path, **options)
        self.labels = labels or []
        self._images: List[Dict[str, Any]] = []
        self._annotation_id = 0

    def setup(self) -> None:
        """Create output directory."""
        super().setup()
        os.makedirs(os.path.dirname(self.path) or '.', exist_ok=True)

    def write_stream(self, records: Iterator[Dict[str, Any]]) -> None:
        """Write records as CVAT XML format.

        Args:
            records: iterator of sample dictionaries
        """
        for record in records:
            self._images.append(record)

    def close(self) -> None:
        """Generate and write the CVAT XML file."""
        root = ET.Element('annotations')

        meta = ET.SubElement(root, 'meta')
        labels_elem = ET.SubElement(meta, 'labels')
        for label in self.labels:
            label_elem = ET.SubElement(labels_elem, 'label')
            name_elem = ET.SubElement(label_elem, 'name')
            name_elem.text = label

        for image_data in self._images:
            image_id = image_data.get('id', 0)
            file_name = image_data.get('file_name', f'image_{image_id}.jpg')
            width = image_data.get('width', 0)
            height = image_data.get('height', 0)

            image_elem = ET.SubElement(root, 'image', {
                'id': str(image_id),
                'name': file_name,
                'width': str(width),
                'height': str(height),
            })

            for ann in image_data.get('annotations', []):
                if hasattr(ann, 'bounding_box') and ann.bounding_box:
                    bbox = ann.bounding_box
                    x = bbox[0]
                    y = bbox[1]
                    w = bbox[2]
                    h = bbox[3]

                    box_elem = ET.SubElement(image_elem, 'box', {
                        'label': ann.label,
                        'xtl': str(x),
                        'ytl': str(y),
                        'xbr': str(x + w),
                        'ybr': str(y + h),
                    })

                elif hasattr(ann, 'points') and ann.points:
                    points_list = []
                    for shape in ann.points:
                        for x, y in shape:
                            points_list.append(f'{x},{y}')
                    points_str = ';'.join(points_list)

                    poly_elem = ET.SubElement(image_elem, 'polygon', {
                        'label': ann.label or 'unknown',
                        'points': points_str,
                    })

        tree = ET.ElementTree(root)
        ET.indent(tree, space='  ')
        tree.write(self.path, encoding='utf-8', xml_declaration=True)
