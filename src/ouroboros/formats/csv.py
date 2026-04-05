"""
CSV format adapter for Ouroboros.

Provides streaming read/write support for CSV files.
"""

import csv
from typing import Dict, Any, List, Iterator, Optional, Union
from pathlib import Path

from ouroboros.core.adapter import ReaderBase, WriterBase
from ouroboros.core.labels import Label


class CSVReader(ReaderBase):
    """Reader for CSV files.

    Supports streaming read from CSV files with automatic type inference.
    """

    def __init__(
        self,
        path: str,
        columns: Optional[List[str]] = None,
        delimiter: str = ",",
        quotechar: str = '"',
        encoding: str = "utf-8",
        skip_rows: int = 0,
        header: bool = True,
    ):
        """Initialize the CSV reader.

        Args:
            path: path to the CSV file
            columns: list of column names (None = use header row)
            delimiter: field delimiter
            quotechar: quoting character
            encoding: file encoding
            skip_rows: number of rows to skip at the start
            header: whether the first row is a header
        """
        super().__init__()
        self.path = Path(path)
        self.columns = columns
        self.delimiter = delimiter
        self.quotechar = quotechar
        self.encoding = encoding
        self.skip_rows = skip_rows
        self.header = header
        self._file = None
        self._reader = None
        self._column_names: Optional[List[str]] = None

    def _open(self):
        """Open the CSV file."""
        self._file = open(self.path, "r", encoding=self.encoding, newline="")
        self._reader = csv.reader(
            self._file,
            delimiter=self.delimiter,
            quotechar=self.quotechar,
        )

        for _ in range(self.skip_rows):
            next(self._reader, None)

        if self.header:
            self._column_names = next(self._reader, None)
            if self.columns is None:
                self.columns = self._column_names
        elif self.columns:
            self._column_names = self.columns
        else:
            first_row = next(self._reader, None)
            if first_row:
                self._column_names = [f"col_{i}" for i in range(len(first_row))]
                self._file.seek(0)
                self._reader = csv.reader(
                    self._file,
                    delimiter=self.delimiter,
                    quotechar=self.quotechar,
                )
                for _ in range(self.skip_rows):
                    next(self._reader, None)

    def _close(self):
        """Close the CSV file."""
        if self._file:
            self._file.close()
            self._file = None
            self._reader = None

    def read_stream(self) -> Iterator[Dict[str, Any]]:
        """Stream records from the CSV file.

        Yields:
            Dictionary representing each row
        """
        self._open()
        try:
            for row in self._reader:
                if self._column_names and len(row) == len(self._column_names):
                    record = dict(zip(self._column_names, row))
                else:
                    record = {"value": row}
                yield record
        finally:
            self._close()

    def read_all(self) -> List[Dict[str, Any]]:
        """Read all records from the CSV file.

        Returns:
            List of all records
        """
        return list(self.read_stream())


class CSVWriter(WriterBase):
    """Writer for CSV files.

    Supports writing to CSV files with configurable options.
    """

    def __init__(
        self,
        path: str,
        columns: Optional[List[str]] = None,
        delimiter: str = ",",
        quotechar: str = '"',
        encoding: str = "utf-8",
        header: bool = True,
    ):
        """Initialize the CSV writer.

        Args:
            path: path to the output CSV file
            columns: list of column names
            delimiter: field delimiter
            quotechar: quoting character
            encoding: file encoding
            header: whether to write header row
        """
        super().__init__()
        self.path = Path(path)
        self.columns = columns
        self.delimiter = delimiter
        self.quotechar = quotechar
        self.encoding = encoding
        self.header = header
        self._file = None
        self._writer = None
        self._record_count = 0

    def _open(self):
        """Open the CSV file for writing."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._file = open(self.path, "w", encoding=self.encoding, newline="")
        self._writer = csv.writer(
            self._file,
            delimiter=self.delimiter,
            quotechar=self.quotechar,
            quoting=csv.QUOTE_MINIMAL,
        )

    def _close(self):
        """Close the CSV file."""
        if self._file:
            self._file.close()
            self._file = None
            self._writer = None

    def write_stream(self, records: List[Dict[str, Any]]) -> None:
        """Write records to the CSV file.

        Args:
            records: list of record dictionaries to write
        """
        if not records:
            return

        for record in records:
            if self.columns is None:
                self.columns = list(record.keys())
                if self.header:
                    self._writer.writerow(self.columns)

            if isinstance(record, dict):
                row = [record.get(col, "") for col in self.columns]
            else:
                row = list(record) if hasattr(record, "__iter__") else [record]

            self._writer.writerow(row)
            self._record_count += 1

    def __enter__(self):
        """Context manager entry."""
        self._open()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self._close()
        return False


def csv_to_coco(
    input_path: str,
    output_path: str,
    image_column: str = "image_path",
    label_column: str = "label",
    bbox_column: Optional[str] = None,
) -> Dict[str, Any]:
    """Convert CSV to COCO format.

    Args:
        input_path: path to input CSV file
        output_path: path to output COCO JSON file
        image_column: column name for image path
        label_column: column name for label/category
        bbox_column: column name for bounding box (JSON string format)

    Returns:
        dictionary with conversion statistics
    """
    import json

    reader = CSVReader(input_path)
    records = reader.read_all()

    images = []
    annotations = []
    categories = []
    ann_id = 1
    cat_id = 1
    seen_categories = {}

    for record in records:
        image_id = len(images) + 1
        images.append({
            "id": image_id,
            "file_name": record.get(image_column, f"image_{image_id}.jpg"),
            "width": 0,
            "height": 0,
        })

        label = record.get(label_column, "unknown")
        if label not in seen_categories:
            seen_categories[label] = cat_id
            categories.append({"id": cat_id, "name": label, "supercategory": ""})
            cat_id += 1

        bbox = None
        if bbox_column and record.get(bbox_column):
            try:
                bbox = json.loads(record[bbox_column])
            except json.JSONDecodeError:
                bbox = None

        ann = {
            "id": ann_id,
            "image_id": image_id,
            "category_id": seen_categories[label],
        }
        if bbox:
            ann["bbox"] = bbox
            ann["area"] = bbox[2] * bbox[3] if len(bbox) == 4 else 0
            ann["iscrowd"] = 0
            ann["segmentation"] = []

        annotations.append(ann)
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
        "annotations": len(annotations),
        "categories": len(categories),
        "output_file": str(output_p),
    }


def csv_to_alpaca(
    input_path: str,
    output_path: str,
    instruction_column: str = "instruction",
    input_column: str = "input",
    output_column: str = "output",
) -> Dict[str, Any]:
    """Convert CSV to Alpaca format.

    Args:
        input_path: path to input CSV file
        output_path: path to output Alpaca JSON file
        instruction_column: column name for instruction
        input_column: column name for input
        output_column: column name for output

    Returns:
        dictionary with conversion statistics
    """
    import json

    reader = CSVReader(input_path)
    records = reader.read_all()

    alpaca_records = []
    for record in records:
        alpaca_records.append({
            "instruction": record.get(instruction_column, ""),
            "input": record.get(input_column, ""),
            "output": record.get(output_column, ""),
        })

    output_p = Path(output_path)
    output_p.parent.mkdir(parents=True, exist_ok=True)
    with open(output_p, "w", encoding="utf-8") as f:
        json.dump(alpaca_records, f, ensure_ascii=False, indent=2)

    return {"converted": len(alpaca_records), "output_file": str(output_p)}


def alpaca_to_csv(
    input_path: str,
    output_path: str,
    include_header: bool = True,
) -> Dict[str, Any]:
    """Convert Alpaca format to CSV.

    Args:
        input_path: path to input Alpaca JSON file
        output_path: path to output CSV file
        include_header: whether to include header row

    Returns:
        dictionary with conversion statistics
    """
    import json

    with open(input_path, "r", encoding="utf-8") as f:
        records = json.load(f)

    writer = CSVWriter(output_path, header=include_header)

    with writer:
        for record in records:
            writer.write_stream([{
                "instruction": record.get("instruction", ""),
                "input": record.get("input", ""),
                "output": record.get("output", ""),
            }])

    return {"converted": len(records), "output_file": str(output_path)}
