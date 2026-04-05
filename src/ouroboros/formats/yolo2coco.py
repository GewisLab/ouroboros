"""
YOLO to COCO converter for Ouroboros.

Converts YOLO format annotations to COCO format.
"""

import json
import os
from typing import Dict, Any, List, Optional
from pathlib import Path

from ouroboros.core.adapter import ReaderBase
from ouroboros.formats.yolo import YOLOReader
from ouroboros.formats.coco import COCOWriter


def yolo_to_coco(
    input_path: str,
    output_path: str,
    subset: str = "train",
    copy_images: bool = True,
) -> Dict[str, Any]:
    """Convert YOLO format to COCO format.

    Args:
        input_path: path to YOLO dataset directory
        output_path: path to output directory
        subset: which subset to convert ('train', 'val', or 'all')
        copy_images: whether to copy images to output directory

    Returns:
        dictionary with conversion statistics
    """
    input_path = Path(input_path)
    output_path = Path(output_path)
    output_path.mkdir(parents=True, exist_ok=True)

    reader = YOLOReader(str(input_path))
    names_file = reader._find_names_file()
    labels = reader._read_labels(str(names_file)) if names_file and names_file.exists() else []

    categories_file = output_path / "_categories.json"
    with open(categories_file, 'w') as f:
        json.dump(labels, f, indent=2)

    images_dir = output_path / "images" / subset
    annotations_dir = output_path / "annotations"
    images_dir.mkdir(parents=True, exist_ok=True)
    annotations_dir.mkdir(parents=True, exist_ok=True)

    writer = COCOWriter(
        str(annotations_dir / f"instances_{subset}.json"),
        categories=labels
    )

    count = 0
    with writer:
        for sample in reader.read_stream():
            writer.write_stream([sample])
            count += 1

            if copy_images:
                import shutil
                src = Path(sample['file_name'])
                dst = images_dir / src.name
                if src.exists() and not dst.exists():
                    shutil.copy(src, dst)

    return {
        'converted': count,
        'categories': len(labels),
        'output_dir': str(output_path),
    }


class YOLO2COCOConverter:
    """Converter from YOLO to COCO format."""

    formats = ['YOLO2COCO']

    def __init__(self, copy_fn=None):
        """Initialize the converter.

        Args:
            copy_fn: optional function to copy media files
        """
        self.copy_fn = copy_fn
        self.labels = []
        self.output_folder = ""

    def __call__(
        self,
        input_folder: str,
        output_folder: str,
        FORMAT: str = "YOLO2COCO"
    ) -> None:
        """Convert YOLO format to COCO format.

        Args:
            input_folder: path to input YOLO dataset
            output_folder: path to output COCO dataset
            FORMAT: format pair (must be YOLO2COCO)
        """
        if FORMAT not in self.formats:
            raise ValueError(f"Format {FORMAT} not supported by {self.__class__.__name__}")

        self.output_folder = output_folder
        self._ensure_folder_exists_and_is_clear(output_folder)

        result = yolo_to_coco(input_folder, output_folder, copy_images=self.copy_fn is not None)
        return result

    def _ensure_folder_exists_and_is_clear(self, folder: str) -> None:
        """Ensure folder exists and is empty.

        Args:
            folder: path to folder
        """
        import shutil
        folder = Path(folder)
        if folder.exists():
            shutil.rmtree(folder)
        folder.mkdir(parents=True, exist_ok=True)
