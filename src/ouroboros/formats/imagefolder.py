"""
ImageFolder format adapter for Ouroboros.

Provides read support for image folder structures where subdirectories
are used as class labels.
"""

import os
from typing import Dict, Any, List, Iterator, Optional
from pathlib import Path

from ouroboros.core.adapter import ReaderBase, WriterBase


IMAGE_EXTENSIONS = {
    ".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp",
    ".tif", ".tiff", ".ico", ".jfif", ".jp2", ".j2k",
}


class ImageFolderReader(ReaderBase):
    """Reader for image folder structure.

    ImageFolder expects a directory structure where:
    - Each subdirectory represents a class label
    - Images in each subdirectory belong to that class

    Example:
        dataset/
            class_a/
                img1.jpg
                img2.jpg
            class_b/
                img3.jpg
                img4.jpg
    """

    def __init__(
        self,
        path: str,
        recursive: bool = False,
        extensions: Optional[List[str]] = None,
    ):
        """Initialize the ImageFolder reader.

        Args:
            path: path to the image folder dataset
            recursive: whether to scan subdirectories recursively
            extensions: list of image extensions to include (None = all supported)
        """
        super().__init__()
        self.path = Path(path)
        self.recursive = recursive
        self.extensions = extensions or list(IMAGE_EXTENSIONS)
        if not self.extensions[0].startswith("."):
            self.extensions = ["." + ext.lstrip(".") for ext in self.extensions]

    def _is_image(self, filename: str) -> bool:
        """Check if file is an image based on extension."""
        ext = Path(filename).suffix.lower()
        return ext in self.extensions

    def _scan_folder(self) -> List[tuple]:
        """Scan folder and return list of (filepath, label) tuples.

        Returns:
            list of (image_path, label) tuples
        """
        samples = []

        if self.recursive:
            for root, dirs, files in os.walk(self.path):
                root_path = Path(root)
                label = root_path.relative_to(self.path).parts[-1] if root_path != self.path else ""

                for file in files:
                    if self._is_image(file):
                        samples.append((root_path / file, label if label else "default"))
        else:
            for item in self.path.iterdir():
                if item.is_dir():
                    label = item.name
                    for file in item.iterdir():
                        if file.is_file() and self._is_image(file.name):
                            samples.append((file, label))
                elif item.is_file() and self._is_image(item.name):
                    samples.append((item, "default"))

        return samples

    def read_stream(self) -> Iterator[Dict[str, Any]]:
        """Stream image records from the folder.

        Yields:
            Dictionary with image path and label
        """
        samples = self._scan_folder()

        for idx, (img_path, label) in enumerate(samples):
            yield {
                "id": idx,
                "image": str(img_path),
                "label": label,
                "relative_path": str(img_path.relative_to(self.path)),
            }

    def read_all(self) -> List[Dict[str, Any]]:
        """Read all image records.

        Returns:
            List of all image records
        """
        return list(self.read_stream())

    def get_classes(self) -> List[str]:
        """Get list of unique class labels.

        Returns:
            sorted list of class names
        """
        samples = self._scan_folder()
        return sorted(set(label for _, label in samples))


class ImageFolderWriter(WriterBase):
    """Writer for image folder structure."""

    def __init__(
        self,
        path: str,
        create_dirs: bool = True,
    ):
        """Initialize the ImageFolder writer.

        Args:
            path: path to output directory
            create_dirs: whether to create class directories automatically
        """
        super().__init__()
        self.path = Path(path)
        self.create_dirs = create_dirs
        self._record_count = 0

    def write_stream(self, records: List[Dict[str, Any]]) -> None:
        """Write image records to folder structure.

        Args:
            records: list of image records with 'image' and 'label' fields
        """
        for record in records:
            image_path = record.get("image", "")
            label = record.get("label", "default")

            if not image_path:
                continue

            src_path = Path(image_path)
            if not src_path.is_absolute():
                src_path = self.path.parent / src_path

            if self.create_dirs:
                dst_dir = self.path / label
                dst_dir.mkdir(parents=True, exist_ok=True)
                dst_path = dst_dir / src_path.name
            else:
                dst_path = self.path / src_path.name

            if src_path.exists():
                import shutil
                shutil.copy2(src_path, dst_path)

            self._record_count += 1

    def __enter__(self):
        """Context manager entry."""
        if self.create_dirs:
            self.path.mkdir(parents=True, exist_ok=True)
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        return False


def imagefolder_to_coco(
    input_path: str,
    output_path: str,
    recursive: bool = False,
) -> Dict[str, Any]:
    """Convert ImageFolder to COCO format.

    Args:
        input_path: path to ImageFolder dataset
        output_path: path to output COCO JSON file
        recursive: whether to scan subdirectories recursively

    Returns:
        dictionary with conversion statistics
    """
    import json

    reader = ImageFolderReader(input_path, recursive=recursive)
    records = reader.read_all()

    images = []
    annotations = []
    categories = []
    seen_labels = {}
    ann_id = 1
    img_id = 1

    for record in records:
        label = record["label"]

        if label not in seen_labels:
            cat_id = len(seen_labels) + 1
            seen_labels[label] = cat_id
            categories.append({
                "id": cat_id,
                "name": label,
                "supercategory": "",
            })

        images.append({
            "id": img_id,
            "file_name": record["relative_path"],
            "width": 0,
            "height": 0,
        })

        annotations.append({
            "id": ann_id,
            "image_id": img_id,
            "category_id": seen_labels[label],
            "bbox": [],
            "area": 0,
            "iscrowd": 0,
        })

        img_id += 1
        ann_id += 1

    coco_output = {
        "images": images,
        "annotations": annotations,
        "categories": categories,
    }

    output_p = Path(output_path)
    output_p.parent.mkdir(parents=True, exist_ok=True)
    with open(output_p, "w", encoding="utf-8") as f:
        json.dump(coco_output, f, indent=2)

    return {
        "converted": len(images),
        "categories": len(categories),
        "output_file": str(output_p),
    }


def imagefolder_to_alpaca(
    input_path: str,
    output_path: str,
    recursive: bool = False,
) -> Dict[str, Any]:
    """Convert ImageFolder to Alpaca format.

    Args:
        input_path: path to ImageFolder dataset
        output_path: path to output Alpaca JSON file
        recursive: whether to scan subdirectories recursively

    Returns:
        dictionary with conversion statistics
    """
    import json

    reader = ImageFolderReader(input_path, recursive=recursive)
    records = reader.read_all()

    alpaca_records = []
    for record in records:
        alpaca_records.append({
            "instruction": f"Classify this image into one of the following categories: {', '.join(reader.get_classes())}",
            "input": f"Image: {record['relative_path']}",
            "output": record["label"],
        })

    output_p = Path(output_path)
    output_p.parent.mkdir(parents=True, exist_ok=True)
    with open(output_p, "w", encoding="utf-8") as f:
        json.dump(alpaca_records, f, ensure_ascii=False, indent=2)

    return {"converted": len(alpaca_records), "output_file": str(output_p)}
