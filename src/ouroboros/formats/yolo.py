"""
YOLO format adapter for Ouroboros.
"""

import os
import json
from pathlib import Path
from typing import Dict, Any, List, Iterator, Optional

from ouroboros.core.adapter import ReaderBase, WriterBase


class YOLOReader(ReaderBase):
    """Reader for YOLO format annotations.

    YOLO format consists of:
    - One .txt file per image, containing one row per object
    - Each row: class_id x_center y_center width height (normalized 0-1)
    - obj.names file containing class names
    """

    @property
    def format_name(self) -> str:
        return "yolo"

    def _parse_class_names(self) -> Dict[int, str]:
        """Parse class names from obj.names file."""
        names_file = self._find_names_file()
        if not names_file:
            return {}

        class_names = {}
        with open(names_file, 'r', encoding='utf-8') as f:
            for idx, line in enumerate(f):
                line = line.strip()
                if line:
                    class_names[idx] = line
        return class_names

    def _find_names_file(self) -> Optional[Path]:
        """Find the class names file (obj.names or data.yaml)."""
        path = self.path

        names_file = path / "obj.names"
        if names_file.exists():
            return names_file

        data_yaml = path / "data.yaml"
        if data_yaml.exists():
            return data_yaml

        for parent in path.parents:
            names_file = parent / "obj.names"
            if names_file.exists():
                return names_file
            data_yaml = parent / "data.yaml"
            if data_yaml.exists():
                return data_yaml

        return None

    def _get_image_files(self) -> List[Path]:
        """Get all image files in the dataset."""
        image_extensions = {'.jpg', '.jpeg', '.png', '.bmp', '.tif', '.tiff'}
        image_files = []

        for ext in image_extensions:
            image_files.extend(self.path.glob(f"**/*{ext}"))

        return sorted(image_files)

    def _get_label_file(self, image_file: Path) -> Optional[Path]:
        """Get the corresponding label file for an image."""
        label_file = image_file.with_suffix('.txt')
        if label_file.exists():
            return label_file

        label_file = self.path / "labels" / image_file.stem / (image_file.stem + '.txt')
        if label_file.exists():
            return label_file

        return None

    def read_stream(self) -> Iterator[Dict[str, Any]]:
        """Read YOLO annotations as a stream of samples.

        Yields:
            Dictionary with image path and annotations
        """
        class_names = self._parse_class_names()
        image_files = self._get_image_files()

        for image_file in image_files:
            sample = {
                'id': image_file.stem,
                'file_name': str(image_file),
                'width': 0,
                'height': 0,
                'annotations': [],
            }

            label_file = self._get_label_file(image_file)
            if label_file:
                with open(label_file, 'r', encoding='utf-8') as f:
                    for line in f:
                        parts = line.strip().split()
                        if len(parts) >= 5:
                            class_id = int(parts[0])
                            x_center = float(parts[1])
                            y_center = float(parts[2])
                            width = float(parts[3])
                            height = float(parts[4])

                            x = (x_center - width / 2)
                            y = (y_center - height / 2)

                            from ouroboros.core.labels import Detection
                            detection = Detection(
                                label=class_names.get(class_id, f'class_{class_id}'),
                                category_id=class_id,
                                bounding_box=[x, y, width, height],
                                confidence=None,
                            )
                            sample['annotations'].append(detection)

            yield sample


class YOLOWriter(WriterBase):
    """Writer for YOLO format annotations.

    YOLO format consists of:
    - One .txt file per image, containing one row per object
    - Each row: class_id x_center y_center width height (normalized 0-1)
    - data.yaml or obj.names file containing class names
    """

    def __init__(
        self,
        path: str,
        classes: List[str],
        **options
    ):
        """Initialize YOLO writer.

        Args:
            path: output directory path
            classes: list of class names
            **options: additional options
        """
        super().__init__(path, **options)
        self.classes = classes
        self._class_to_id = {cls: idx for idx, cls in enumerate(classes)}

    def setup(self) -> None:
        """Create output directories and class names file."""
        super().setup()

        os.makedirs(self.path, exist_ok=True)

        yaml_content = {
            'path': str(self.path),
            'train': 'images/train',
            'val': 'images/val',
            'nc': len(self.classes),
            'names': self.classes,
        }

        yaml_path = os.path.join(self.path, 'data.yaml')
        with open(yaml_path, 'w', encoding='utf-8') as f:
            for key, value in yaml_content.items():
                if isinstance(value, list):
                    f.write(f"{key}:\n")
                    for item in value:
                        f.write(f"  - {item}\n")
                else:
                    f.write(f"{key}: {value}\n")

    def write_stream(self, records: Iterator[Dict[str, Any]]) -> None:
        """Write records as YOLO format.

        Args:
            records: iterator of sample dictionaries
        """
        labels_dir = os.path.join(self.path, 'labels')
        os.makedirs(labels_dir, exist_ok=True)

        images_dir = os.path.join(self.path, 'images')
        os.makedirs(images_dir, exist_ok=True)

        for record in records:
            sample_id = record.get('id', 'unknown')
            label_file = os.path.join(labels_dir, f'{sample_id}.txt')

            with open(label_file, 'w', encoding='utf-8') as f:
                for ann in record.get('annotations', []):
                    if hasattr(ann, 'category_id') and ann.category_id is not None:
                        class_id = ann.category_id

                        bbox = ann.bounding_box if hasattr(ann, 'bounding_box') else None
                        if bbox and len(bbox) == 4:
                            x, y, w, h = bbox
                            x_center = x + w / 2
                            y_center = y + h / 2

                            f.write(f"{class_id} {x_center} {y_center} {w} {h}\n")


class YOLOClassificationWriter(YOLOWriter):
    """Writer for YOLO classification format."""

    def __init__(
        self,
        path: str,
        classes: List[str],
        **options
    ):
        super().__init__(path, classes, **options)
        self._created = False

    def write_stream(self, records: Iterator[Dict[str, Any]]) -> None:
        """Write records as YOLO classification format.

        For YOLO classification, the structure is:
        - train/ and val/ directories
        - Each directory contains one subdirectory per class
        - Images are placed in their class subdirectory
        """
        for record in records:
            class_label = None
            file_name = record.get('file_name', 'unknown.jpg')

            for ann in record.get('annotations', []):
                if hasattr(ann, 'label'):
                    class_label = ann.label
                    break

            if class_label is None:
                continue

            class_dir = os.path.join(self.path, class_label)
            os.makedirs(class_dir, exist_ok=True)

            import shutil
            if os.path.exists(file_name):
                dest_path = os.path.join(class_dir, os.path.basename(file_name))
                shutil.copy(file_name, dest_path)
