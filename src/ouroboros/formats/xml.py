"""
XML format adapter for Ouroboros.

Provides read/write support for XML annotation files.
Supports various XML annotation schemes including custom formats.
"""

import xml.etree.ElementTree as ET
from typing import Dict, Any, List, Iterator, Optional, Callable
from pathlib import Path
import json

from ouroboros.core.adapter import ReaderBase, WriterBase


class XMLReader(ReaderBase):
    """Reader for XML annotation files.

    Supports generic XML parsing with configurable element paths.
    """

    def __init__(
        self,
        path: str,
        root_tag: str = "annotation",
        record_tag: str = "image",
        id_attr: str = "id",
    ):
        """Initialize the XML reader.

        Args:
            path: path to the XML file or directory containing XML files
            root_tag: tag name for the root element
            record_tag: tag name for individual records
            id_attr: attribute name for record ID
        """
        super().__init__()
        self.path = Path(path)
        self.root_tag = root_tag
        self.record_tag = record_tag
        self.id_attr = id_attr

    def _parse_file(self, xml_path: Path) -> Dict[str, Any]:
        """Parse a single XML file.

        Args:
            xml_path: path to XML file

        Returns:
            dictionary with parsed data
        """
        tree = ET.parse(xml_path)
        root = tree.getroot()

        record = {
            "id": root.get(self.id_attr, xml_path.stem),
            "file": xml_path.name,
        }

        for child in root:
            tag = child.tag

            if len(child) > 0:
                record[tag] = self._parse_element(child)
            else:
                record[tag] = child.text.strip() if child.text else ""

            if child.attrib:
                record[f"{tag}_attr"] = dict(child.attrib)

        return record

    def _parse_element(self, element: ET.Element) -> Any:
        """Parse XML element recursively.

        Args:
            element: XML element

        Returns:
            parsed data (dict, list, or string)
        """
        if len(element) == 0:
            return element.text.strip() if element.text else ""

        result = {}
        for child in element:
            child_data = self._parse_element(child)
            if child.tag in result:
                if not isinstance(result[child.tag], list):
                    result[child.tag] = [result[child.tag]]
                result[child.tag].append(child_data)
            else:
                result[child.tag] = child_data

        if element.attrib:
            result["_attr"] = dict(element.attrib)

        return result

    def _get_xml_files(self) -> List[Path]:
        """Get list of XML files to read."""
        if self.path.is_file() and self.path.suffix == ".xml":
            return [self.path]
        elif self.path.is_dir():
            return sorted(self.path.glob("*.xml"))
        return []

    def read_stream(self) -> Iterator[Dict[str, Any]]:
        """Stream records from XML files.

        Yields:
            dictionary representing each record
        """
        xml_files = self._get_xml_files()
        if not xml_files:
            raise FileNotFoundError(f"No XML files found in {self.path}")

        for xml_path in xml_files:
            yield self._parse_file(xml_path)

    def read_all(self) -> List[Dict[str, Any]]:
        """Read all records from XML files.

        Returns:
            list of all records
        """
        return list(self.read_stream())


class XMLWriter(WriterBase):
    """Writer for XML annotation files."""

    def __init__(
        self,
        path: str,
        root_tag: str = "annotation",
        record_tag: str = "image",
        indent: bool = True,
    ):
        """Initialize the XML writer.

        Args:
            path: path to output XML file
            root_tag: tag name for the root element
            record_tag: tag name for individual records
            indent: whether to indent XML output
        """
        super().__init__()
        self.path = Path(path)
        self.root_tag = root_tag
        self.record_tag = record_tag
        self.indent = indent
        self._records: List[Dict[str, Any]] = []

    def _create_element(self, data: Dict[str, Any], tag: str) -> ET.Element:
        """Create XML element from dictionary.

        Args:
            data: dictionary data
            tag: element tag name

        Returns:
            XML element
        """
        element = ET.Element(tag)

        for key, value in data.items():
            if key.startswith("_"):
                continue

            if isinstance(value, dict):
                child = self._create_element(value, key)
                element.append(child)
            elif isinstance(value, list):
                for item in value:
                    if isinstance(item, dict):
                        child = self._create_element(item, key)
                        element.append(child)
                    else:
                        child = ET.SubElement(element, key)
                        child.text = str(item)
            else:
                child = ET.SubElement(element, key)
                child.text = str(value) if value is not None else ""

        for key, value in data.items():
            if key.startswith("_attr") and isinstance(value, dict):
                for attr_name, attr_value in value.items():
                    element.set(attr_name, str(attr_value))

        return element

    def write_stream(self, records: List[Dict[str, Any]]) -> None:
        """Write records to XML file.

        Args:
            records: list of record dictionaries to write
        """
        self._records.extend(records)

    def _to_xml_string(self) -> str:
        """Convert records to XML string.

        Returns:
            XML string
        """
        root = ET.Element(self.root_tag)

        for record in self._records:
            element = self._create_element(record, self.record_tag)
            root.append(element)

        if self.indent:
            self._indent(root)

        return ET.tostring(root, encoding="unicode")

    def _indent(self, elem: ET.Element, level: int = 0) -> None:
        """Indent XML element for pretty printing.

        Args:
            elem: XML element
            level: indentation level
        """
        indent = "\n" + level * "  "
        if len(elem):
            if not elem.text or not elem.text.strip():
                elem.text = indent + "  "
            if not elem.tail or not elem.tail.strip():
                elem.tail = indent
            for child in elem:
                self._indent(child, level + 1)
            if not child.tail or not child.tail.strip():
                child.tail = indent
        else:
            if level and (not elem.tail or not elem.tail.strip()):
                elem.tail = indent

    def __enter__(self):
        """Context manager entry."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._records = []
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        if exc_type is None:
            xml_string = self._to_xml_string()
            with open(self.path, "w", encoding="utf-8") as f:
                f.write('<?xml version="1.0" encoding="UTF-8"?>\n')
                f.write(xml_string)
        return False


def xml_to_coco(
    input_path: str,
    output_path: str,
) -> Dict[str, Any]:
    """Convert XML annotations to COCO format.

    Args:
        input_path: path to XML file or directory
        output_path: path to output COCO JSON file

    Returns:
        dictionary with conversion statistics
    """
    reader = XMLReader(input_path)
    records = reader.read_all()

    images = []
    annotations = []
    categories = []
    seen_labels = {}
    ann_id = 1
    img_id = 1

    for record in records:
        images.append({
            "id": img_id,
            "file_name": record.get("filename", record.get("file", f"image_{img_id}.jpg")),
            "width": int(record.get("width", 0)),
            "height": int(record.get("height", 0)),
        })

        box_list = record.get("box", [])
        if not isinstance(box_list, list):
            box_list = [box_list]

        for box in box_list:
            if isinstance(box, dict):
                label = box.get("label", box.get("class", "unknown"))
            else:
                label = "unknown"

            if label not in seen_labels:
                cat_id = len(seen_labels) + 1
                seen_labels[label] = cat_id
                categories.append({
                    "id": cat_id,
                    "name": label,
                    "supercategory": "",
                })

            bbox = []
            if isinstance(box, dict):
                x = float(box.get("x", 0))
                y = float(box.get("y", 0))
                w = float(box.get("w", box.get("width", 0)))
                h = float(box.get("h", box.get("height", 0)))
                bbox = [x, y, w, h]
            else:
                continue

            annotations.append({
                "id": ann_id,
                "image_id": img_id,
                "category_id": seen_labels[label],
                "bbox": bbox,
                "area": bbox[2] * bbox[3] if len(bbox) == 4 else 0,
                "iscrowd": 0,
            })
            ann_id += 1

        img_id += 1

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
        "annotations": len(annotations),
        "categories": len(categories),
        "output_file": str(output_p),
    }


def xml_to_alpaca(
    input_path: str,
    output_path: str,
) -> Dict[str, Any]:
    """Convert XML to Alpaca format.

    Args:
        input_path: path to XML file or directory
        output_path: path to output Alpaca JSON file

    Returns:
        dictionary with conversion statistics
    """
    reader = XMLReader(input_path)
    records = reader.read_all()

    alpaca_records = []
    for record in records:
        text_content = record.get("text", record.get("content", ""))
        if text_content:
            alpaca_records.append({
                "instruction": "Extract and summarize the information from this XML:",
                "input": str(record),
                "output": text_content,
            })

    output_p = Path(output_path)
    output_p.parent.mkdir(parents=True, exist_ok=True)
    with open(output_p, "w", encoding="utf-8") as f:
        json.dump(alpaca_records, f, ensure_ascii=False, indent=2)

    return {"converted": len(alpaca_records), "output_file": str(output_p)}
