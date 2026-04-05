"""
Dataset merger for Ouroboros.
"""

import copy
import json
import os
import shutil
from typing import Dict, Any, List, Optional, Tuple
from pathlib import Path

from ouroboros.core.adapter import ReaderBase


def filter_annotations(annotations: Dict[str, Any], ids: List[int]) -> None:
    """Filter annotations by category IDs.

    Args:
        annotations: COCO annotations dictionary
        ids: list of category IDs to keep
    """
    ids_set = set(ids)
    annotations['annotations'] = [
        x for x in annotations['annotations'] if x['category_id'] in ids_set
    ]
    filtered_image_ids = list(set([x['image_id'] for x in annotations['annotations']]))

    annotations['images'] = [
        x for x in annotations['images'] if x['id'] in filtered_image_ids
    ]
    annotations['categories'] = [
        x for x in annotations['categories'] if x['id'] in ids_set
    ]


def merge_categories(
    merged_categories: List[Dict[str, Any]],
    categories: List[Dict[str, Any]]
) -> None:
    """Merge categories from different datasets.

    Args:
        merged_categories: list to append merged categories to
        categories: categories to merge
    """
    existing_ids = set([x['id'] for x in merged_categories])
    merged_categories.extend([x for x in categories if x['id'] not in existing_ids])


def map_ids(
    annotations: Dict[str, Any],
    source_ids: List[int],
    target_ids: List[int]
) -> None:
    """Map category IDs from source to target.

    Args:
        annotations: COCO annotations dictionary
        source_ids: original category IDs
        target_ids: target category IDs to map to
    """
    id_mapping = {x: y for x, y in zip(source_ids, target_ids)}

    for instance in annotations['annotations']:
        instance['category_id'] = id_mapping.get(instance['category_id'], instance['category_id'])

    for category in annotations['categories']:
        if category['id'] in id_mapping:
            category['id'] = id_mapping[category['id']]


class COCOMerger:
    """Merger for COCO-format datasets.

    Supports merging multiple COCO datasets with category filtering and ID remapping.
    """

    def __init__(self, output_path: str):
        """Initialize the merger.

        Args:
            output_path: path to the output directory
        """
        self.output_path = Path(output_path)
        self._merged: Dict[str, Any] = {
            'annotations': [],
            'categories': [],
            'images': []
        }
        self._current_image_id = 1
        self._current_annotation_id = 1

    def add_dataset(
        self,
        annotations_path: str,
        images_dir: str,
        category_ids: Optional[List[int]] = None,
        output_category_ids: Optional[List[int]] = None,
        prefix_images: bool = True,
    ) -> None:
        """Add a dataset to the merged output.

        Args:
            annotations_path: path to the COCO annotations JSON file
            images_dir: path to the directory containing images
            category_ids: list of category IDs to include (None = all)
            output_category_ids: list of target category IDs to remap to
            prefix_images: whether to prefix image filenames with dataset index
        """
        with open(annotations_path, 'r', encoding='utf-8') as f:
            annotations = json.load(f)

        if category_ids is not None:
            filter_annotations(annotations, category_ids)

            if output_category_ids is not None:
                map_ids(annotations, category_ids, output_category_ids)

        merge_categories(self._merged['categories'], annotations['categories'])

        image_id_to_new = {}
        for image in annotations['images']:
            old_id = image['id']
            image_id_to_new[old_id] = self._current_image_id

            new_image = copy.deepcopy(image)
            new_image['id'] = self._current_image_id

            if prefix_images:
                src_file = os.path.join(images_dir, image['file_name'])
                new_filename = f"{len(self._merged['images']) + 1}_{image['file_name']}"
                dst_file = os.path.join(str(self.output_path), new_filename)
                if os.path.exists(src_file):
                    os.makedirs(os.path.dirname(dst_file), exist_ok=True)
                    shutil.copy(src_file, dst_file)
                new_image['file_name'] = new_filename

            self._merged['images'].append(new_image)
            self._current_image_id += 1

        for ann in annotations['annotations']:
            new_ann = copy.deepcopy(ann)
            new_ann['id'] = self._current_annotation_id
            new_ann['image_id'] = image_id_to_new[ann['image_id']]
            self._merged['annotations'].append(new_ann)
            self._current_annotation_id += 1

    def save(self, annotations_filename: str = "annotations.json") -> str:
        """Save the merged annotations to a JSON file.

        Args:
            annotations_filename: name of the output annotations file

        Returns:
            path to the saved file
        """
        output_file = self.output_path / annotations_filename
        output_file.parent.mkdir(parents=True, exist_ok=True)

        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(self._merged, f, indent=2, ensure_ascii=False)

        return str(output_file)


class DatasetMerger:
    """Generic merger for multiple format datasets.

    Supports merging with transformation and filtering.
    """

    def __init__(self, output_path: str):
        """Initialize the merger.

        Args:
            output_path: path to the output directory
        """
        self.output_path = Path(output_path)
        self.datasets: List[Dict[str, Any]] = []

    def add_source(
        self,
        reader: ReaderBase,
        category_filter: Optional[List[int]] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Add a source dataset to be merged.

        Args:
            reader: reader for the source dataset
            category_filter: optional category IDs to filter
            metadata: optional metadata for this source
        """
        self.datasets.append({
            'reader': reader,
            'category_filter': category_filter,
            'metadata': metadata or {},
        })

    def merge(
        self,
        output_format: str = "coco",
        category_id_map: Optional[Dict[int, int]] = None,
    ) -> Dict[str, Any]:
        """Merge all added datasets.

        Args:
            output_format: output format name
            category_id_map: optional global category ID remapping

        Returns:
            dictionary with merge statistics
        """
        if output_format.lower() == "coco":
            return self._merge_coco(category_id_map)

        raise ValueError(f"Unsupported output format: {output_format}")

    def _merge_coco(
        self,
        category_id_map: Optional[Dict[int, int]] = None,
    ) -> Dict[str, Any]:
        """Merge datasets in COCO format.

        Args:
            category_id_map: optional category ID remapping

        Returns:
            merge statistics
        """
        all_images = []
        all_annotations = []
        all_categories = []
        image_id_counter = 1
        annotation_id_counter = 1
        seen_categories = {}

        for dataset in self.datasets:
            reader = dataset['reader']
            category_filter = dataset['category_filter']

            for sample in reader.read_stream():
                new_image_id = image_id_counter
                all_images.append({
                    'id': new_image_id,
                    'file_name': sample.get('file_name', f'image_{new_image_id}.jpg'),
                    'width': sample.get('width', 0),
                    'height': sample.get('height', 0),
                })
                image_id_counter += 1

                for ann in sample.get('annotations', []):
                    cat_id = getattr(ann, 'category_id', None) or 0

                    if category_filter and cat_id not in category_filter:
                        continue

                    if category_id_map and cat_id in category_id_map:
                        cat_id = category_id_map[cat_id]

                    if cat_id not in seen_categories:
                        seen_categories[cat_id] = {
                            'id': cat_id,
                            'name': getattr(ann, 'label', f'class_{cat_id}'),
                            'supercategory': 'merged',
                        }
                        all_categories.append(seen_categories[cat_id])

                    all_annotations.append({
                        'id': annotation_id_counter,
                        'image_id': new_image_id,
                        'category_id': cat_id,
                        'bbox': getattr(ann, 'bounding_box', [0, 0, 0, 0]),
                        'area': getattr(ann, 'area', 0),
                        'iscrowd': int(getattr(ann, 'is_crowd', False)),
                        'segmentation': [],
                    })
                    annotation_id_counter += 1

        merged = {
            'images': all_images,
            'annotations': all_annotations,
            'categories': all_categories,
        }

        output_file = self.output_path / "_annotations.coco.json"
        output_file.parent.mkdir(parents=True, exist_ok=True)
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(merged, f, indent=2, ensure_ascii=False)

        return {
            'images': len(all_images),
            'annotations': len(all_annotations),
            'categories': len(all_categories),
            'output_file': str(output_file),
        }
