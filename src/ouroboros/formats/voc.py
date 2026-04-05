"""
Pascal VOC format adapter for Ouroboros.
"""

import os
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, Any, List, Iterator, Optional
import shutil

from ouroboros.core.adapter import ReaderBase, WriterBase


class VOCReader(ReaderBase):
    """Reader for Pascal VOC format annotations.

    VOC format uses XML annotation files with the following structure:
    - annotation: root element
        - filename: image filename
        - size: image dimensions
        - object: detection with name, bbox, difficult, etc.
    """

    @property
    def format_name(self) -> str:
        return "voc"

    def _find_xml_files(self) -> List[Path]:
        """Find all XML annotation files in the directory.

        Returns:
            list of XML file paths
        """
        xml_files = list(self.path.glob("**/*.xml"))
        return sorted(xml_files)

    def _parse_bbox(self, bbox_elem) -> Dict[str, float]:
        """Parse bounding box from VOC XML element.

        Args:
            bbox_elem: VOC bndbox XML element

        Returns:
            dictionary with bbox coordinates
        """
        xmin = float(bbox_elem.find('xmin').text)
        ymin = float(bbox_elem.find('ymin').text)
        xmax = float(bbox_elem.find('xmax').text)
        ymax = float(bbox_elem.find('ymax').text)
        return {
            'xmin': xmin,
            'ymin': ymin,
            'xmax': xmax,
            'ymax': ymax,
            'width': xmax - xmin,
            'height': ymax - ymin,
        }

    def read_stream(self) -> Iterator[Dict[str, Any]]:
        """Read VOC annotations as a stream of samples.

        Yields:
            Dictionary with image info and annotations
        """
        xml_files = self._find_xml_files()

        for image_id, xml_file in enumerate(xml_files):
            tree = ET.parse(xml_file)
            root = tree.getroot()

            filename = root.find('filename').text
            size = root.find('size')
            width = int(size.find('width').text)
            height = int(size.find('height').text)

            sample = {
                'id': image_id + 1,
                'file_name': filename,
                'width': width,
                'height': height,
                'annotations': [],
            }

            for obj in root.findall('.//object'):
                name = obj.find('name').text
                difficult = int(obj.find('difficult').text) if obj.find('difficult') is not None else 0

                bbox_elem = obj.find('bndbox')
                bbox = self._parse_bbox(bbox_elem)

                from ouroboros.core.labels import Detection
                detection = Detection(
                    label=name,
                    bounding_box=[bbox['xmin'], bbox['ymin'], bbox['width'], bbox['height']],
                    area=bbox['width'] * bbox['height'],
                    confidence=None,
                    attributes={
                        'difficult': difficult,
                        'pose': obj.find('pose').text if obj.find('pose') is not None else None,
                        'truncated': int(obj.find('truncated').text) if obj.find('truncated') is not None else 0,
                        'occluded': int(obj.find('occluded').text) if obj.find('occluded') is not None else 0,
                    }
                )
                sample['annotations'].append(detection)

            yield sample


class VOCWriter(WriterBase):
    """Writer for Pascal VOC format annotations.

    VOC format uses XML annotation files.
    """

    def __init__(
        self,
        path: str,
        labels: Optional[List[str]] = None,
        **options
    ):
        """Initialize VOC writer.

        Args:
            path: output directory path
            labels: list of label names
            **options: additional options
        """
        super().__init__(path, **options)
        self.labels = labels or []
        self._samples: List[Dict[str, Any]] = []

    def setup(self) -> None:
        """Create output directory."""
        super().setup()
        os.makedirs(self.path, exist_ok=True)

    def write_stream(self, records: Iterator[Dict[str, Any]]) -> None:
        """Write records as VOC XML format.

        Args:
            records: iterator of sample dictionaries
        """
        for record in records:
            self._samples.append(record)

    def close(self) -> None:
        """Generate and write VOC XML files."""
        for sample in self._samples:
            self._write_annotation_file(sample)

    def _write_annotation_file(self, sample: Dict[str, Any]) -> None:
        """Write a single VOC XML annotation file.

        Args:
            sample: sample dictionary
        """
        root = ET.Element('annotation')

        filename = ET.SubElement(root, 'filename')
        filename.text = sample.get('file_name', 'unknown.jpg')

        source = ET.SubElement(root, 'source')
        ET.SubElement(source, 'database').text = 'Ouroboros'
        ET.SubElement(source, 'annotation').text = 'PASCAL VOC'
        ET.SubElement(source, 'image').text = 'Unknown'

        size = ET.SubElement(root, 'size')
        ET.SubElement(size, 'width').text = str(sample.get('width', 0))
        ET.SubElement(size, 'height').text = str(sample.get('height', 0))
        ET.SubElement(size, 'depth').text = '3'

        segmented = ET.SubElement(root, 'segmented')
        segmented.text = '0'

        for ann in sample.get('annotations', []):
            obj = ET.SubElement(root, 'object')

            label = getattr(ann, 'label', 'unknown') if hasattr(ann, 'label') else ann.get('label', 'unknown')
            ET.SubElement(obj, 'name').text = label
            ET.SubElement(obj, 'pose').text = 'Unspecified'
            ET.SubElement(obj, 'truncated').text = str(ann.attributes.get('truncated', 0) if hasattr(ann, 'attributes') else 0)
            ET.SubElement(obj, 'difficult').text = str(ann.attributes.get('difficult', 0) if hasattr(ann, 'attributes') else 0)

            bbox = getattr(ann, 'bounding_box', None) if hasattr(ann, 'bounding_box') else ann.get('bounding_box')
            if bbox:
                bndbox = ET.SubElement(obj, 'bndbox')
                if len(bbox) == 4:
                    x, y, w, h = bbox
                    ET.SubElement(bndbox, 'xmin').text = str(int(x))
                    ET.SubElement(bndbox, 'ymin').text = str(int(y))
                    ET.SubElement(bndbox, 'xmax').text = str(int(x + w))
                    ET.SubElement(bndbox, 'ymax').text = str(int(y + h))
                elif len(bbox) == 2:
                    ET.SubElement(bndbox, 'xmin').text = '0'
                    ET.SubElement(bndbox, 'ymin').text = '0'
                    ET.SubElement(bndbox, 'xmax').text = str(int(bbox[0]))
                    ET.SubElement(bndbox, 'ymax').text = str(int(bbox[1]))

        xml_path = Path(self.path) / Path(sample.get('file_name', 'unknown.jpg')).with_suffix('.xml')
        xml_path.parent.mkdir(parents=True, exist_ok=True)

        tree = ET.ElementTree(root)
        ET.indent(tree, space='  ')
        tree.write(xml_path, encoding='utf-8', xml_declaration=True)


class VOC2COCOConverter:
    """Converter from VOC to COCO format."""

    formats = ['VOC2COCO']

    def __init__(self, copy_fn=None):
        self.copy_fn = copy_fn

    def __call__(
        self,
        input_folder: str,
        output_folder: str,
        FORMAT: str = "VOC2COCO"
    ) -> None:
        """Convert VOC format to COCO format.

        Args:
            input_folder: path to VOC dataset
            output_folder: path to output COCO dataset
            FORMAT: format pair (must be VOC2COCO)
        """
        if FORMAT not in self.formats:
            raise ValueError(f"Format {FORMAT} not supported")

        from ouroboros.formats.coco import COCOWriter
        from ouroboros.formats.voc import VOCReader

        reader = VOCReader(input_folder)
        writer = COCOWriter(
            str(Path(output_folder) / "annotations.json"),
            categories=[]
        )

        all_samples = list(reader.read_stream())

        unique_labels = list(set(
            ann.label if hasattr(ann, 'label') else ann.get('label')
            for sample in all_samples
            for ann in sample.get('annotations', [])
        ))
        categories = [
            {'id': i + 1, 'name': name, 'supercategory': 'none'}
            for i, name in enumerate(sorted(unique_labels))
        ]

        label_to_id = {c['name']: c['id'] for c in categories}
        writer = COCOWriter(str(Path(output_folder) / "annotations.json"), categories=categories)

        import shutil
        if Path(output_folder).exists():
            shutil.rmtree(output_folder)
        Path(output_folder).mkdir(parents=True)

        with writer:
            for sample in all_samples:
                for ann in sample.get('annotations', []):
                    if hasattr(ann, 'category_id'):
                        ann.category_id = label_to_id.get(getattr(ann, 'label', ''), 0)
                    elif 'category_id' in ann:
                        ann['category_id'] = label_to_id.get(ann.get('label', ''), 0)
                writer.write_stream([sample])

        return {'converted': len(all_samples), 'categories': len(categories)}
