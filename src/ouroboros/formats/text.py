"""
Text format adapter for Ouroboros.

Provides streaming read/write support for plain text files.
"""

from typing import Dict, Any, List, Iterator, Optional, Union
from pathlib import Path

from ouroboros.core.adapter import ReaderBase, WriterBase
from ouroboros.core.labels import Text


class TextReader(ReaderBase):
    """Reader for plain text files.

    Supports streaming read from text files with various encodings.
    """

    def __init__(
        self,
        path: str,
        encoding: str = "utf-8",
        skip_rows: int = 0,
        strip_lines: bool = True,
    ):
        """Initialize the text reader.

        Args:
            path: path to the text file
            encoding: file encoding
            skip_rows: number of rows to skip at the start
            strip_lines: whether to strip whitespace from lines
        """
        super().__init__()
        self.path = Path(path)
        self.encoding = encoding
        self.skip_rows = skip_rows
        self.strip_lines = strip_lines
        self._file = None

    def read_stream(self) -> Iterator[Dict[str, Any]]:
        """Stream text lines from the file.

        Yields:
            Dictionary with 'id', 'text' for each line
        """
        self._file = open(self.path, "r", encoding=self.encoding)

        for _ in range(self.skip_rows):
            next(self._file, None)

        for i, line in enumerate(self._file, self.skip_rows + 1):
            text = line
            if self.strip_lines:
                text = text.strip()
            if text:
                yield {
                    "id": i,
                    "text": text,
                }

        self._file.close()
        self._file = None

    def read_all(self) -> List[Dict[str, Any]]:
        """Read all text lines from the file.

        Returns:
            List of all text records
        """
        return list(self.read_stream())


class TextWriter(WriterBase):
    """Writer for plain text files.

    Supports writing text lines to files.
    """

    def __init__(
        self,
        path: str,
        encoding: str = "utf-8",
        append: bool = False,
    ):
        """Initialize the text writer.

        Args:
            path: path to the output text file
            encoding: file encoding
            append: whether to append to existing file
        """
        super().__init__()
        self.path = Path(path)
        self.encoding = encoding
        self.append = append
        self._file = None
        self._record_count = 0

    def write_stream(self, records: List[Dict[str, Any]]) -> None:
        """Write text records to the file.

        Args:
            records: list of text records with 'text' field
        """
        if not records:
            return

        for record in records:
            text = ""
            if isinstance(record, dict):
                text = record.get("text", "")
            elif isinstance(record, str):
                text = record
            else:
                text = str(record)

            self._file.write(text + "\n")
            self._record_count += 1

    def __enter__(self):
        """Context manager entry."""
        mode = "a" if self.append else "w"
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._file = open(self.path, mode, encoding=self.encoding)
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        if self._file:
            self._file.close()
            self._file = None
        return False


def text_to_alpaca(
    input_path: str,
    output_path: str,
    instruction: str = "Please summarize the following text:",
    input_key: str = "text",
) -> Dict[str, Any]:
    """Convert text lines to Alpaca format.

    Args:
        input_path: path to input text file
        output_path: path to output Alpaca JSON file
        instruction: instruction to use for all records
        input_key: field name for input text

    Returns:
        dictionary with conversion statistics
    """
    import json

    reader = TextReader(input_path)
    records = reader.read_all()

    alpaca_records = []
    for record in records:
        alpaca_records.append({
            "instruction": instruction,
            "input": record.get(input_key, ""),
            "output": "",
        })

    output_p = Path(output_path)
    output_p.parent.mkdir(parents=True, exist_ok=True)
    with open(output_p, "w", encoding="utf-8") as f:
        json.dump(alpaca_records, f, ensure_ascii=False, indent=2)

    return {"converted": len(alpaca_records), "output_file": str(output_p)}


def alpaca_to_text(
    input_path: str,
    output_path: str,
    field: str = "output",
) -> Dict[str, Any]:
    """Convert Alpaca format to text (output field only).

    Args:
        input_path: path to input Alpaca JSON file
        output_path: path to output text file
        field: which field to extract ('input', 'output', or 'instruction')

    Returns:
        dictionary with conversion statistics
    """
    import json

    with open(input_path, "r", encoding="utf-8") as f:
        records = json.load(f)

    output_p = Path(output_path)
    output_p.parent.mkdir(parents=True, exist_ok=True)

    count = 0
    with open(output_p, "w", encoding="utf-8") as f:
        for record in records:
            text = record.get(field, "")
            if text:
                f.write(text + "\n")
                count += 1

    return {"converted": count, "output_file": str(output_p)}


def jsonl_to_text(
    input_path: str,
    output_path: str,
    text_field: str = "text",
) -> Dict[str, Any]:
    """Convert JSONL to plain text (one field only).

    Args:
        input_path: path to input JSONL file
        output_path: path to output text file
        text_field: field name to extract

    Returns:
        dictionary with conversion statistics
    """
    import json

    output_p = Path(output_path)
    output_p.parent.mkdir(parents=True, exist_ok=True)

    count = 0
    with open(input_path, "r", encoding="utf-8") as fin:
        with open(output_p, "w", encoding="utf-8") as fout:
            for line in fin:
                if line.strip():
                    record = json.loads(line)
                    text = record.get(text_field, "")
                    if text:
                        fout.write(text + "\n")
                        count += 1

    return {"converted": count, "output_file": str(output_p)}


def text_to_jsonl(
    input_path: str,
    output_path: str,
    id_start: int = 0,
) -> Dict[str, Any]:
    """Convert plain text to JSONL format.

    Args:
        input_path: path to input text file
        output_path: path to output JSONL file
        id_start: starting ID for records

    Returns:
        dictionary with conversion statistics
    """
    import json

    reader = TextReader(input_path)
    records = reader.read_all()

    output_p = Path(output_path)
    output_p.parent.mkdir(parents=True, exist_ok=True)

    count = 0
    with open(output_p, "w", encoding="utf-8") as f:
        for record in records:
            jsonl_record = {
                "id": record.get("id", id_start + count),
                "text": record.get("text", ""),
            }
            f.write(json.dumps(jsonl_record, ensure_ascii=False) + "\n")
            count += 1

    return {"converted": count, "output_file": str(output_p)}
