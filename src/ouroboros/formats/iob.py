"""
IOB/BIO format adapter for Ouroboros.

Provides read/write support for IOB/BIO formatted NER (Named Entity Recognition) files.
Commonly used for sequence labeling tasks.
"""

import re
from typing import Dict, Any, List, Iterator, Optional, Tuple
from pathlib import Path

from ouroboros.core.adapter import ReaderBase, WriterBase


class IOBReader(ReaderBase):
    """Reader for IOB/BIO formatted NER files.

    Supports both IOB1 and IOB2 tagging schemes.
    """

    def __init__(
        self,
        path: str,
        scheme: str = "iob2",
        delimiter: str = " ",
        has_header: bool = False,
    ):
        """Initialize the IOB reader.

        Args:
            path: path to the IOB/BIO file
            scheme: tagging scheme ('iob1', 'iob2', or 'bio')
            delimiter: token/tag separator
            has_header: whether file has a header line
        """
        super().__init__()
        self.path = Path(path)
        self.scheme = scheme.lower()
        self.delimiter = delimiter
        self.has_header = has_header

    def _parse_token_tag(self, line: str) -> Optional[Tuple[str, str]]:
        """Parse a token-tag line.

        Args:
            line: line to parse

        Returns:
            tuple of (token, tag) or None
        """
        line = line.strip()
        if not line:
            return None

        parts = line.split(self.delimiter)
        if len(parts) >= 2:
            token = self.delimiter.join(parts[:-1])
            tag = parts[-1]
        else:
            token = parts[0]
            tag = "O"

        return token, tag

    def _group_entities(
        self,
        tokens: List[str],
        tags: List[str],
    ) -> List[Dict[str, Any]]:
        """Group tokens into entities.

        Args:
            tokens: list of tokens
            tags: list of IOB tags

        Returns:
            list of entity dictionaries
        """
        entities = []
        current_entity = None
        current_tokens = []

        for i, (token, tag) in enumerate(zip(tokens, tags)):
            if tag.startswith("B-"):
                if current_entity:
                    entities.append({
                        "text": " ".join(current_tokens),
                        "type": current_entity,
                        "start": i - len(current_tokens),
                        "end": i,
                        "tokens": current_tokens,
                    })
                current_entity = tag[2:]
                current_tokens = [token]
            elif tag.startswith("I-") and current_entity:
                if tag[2:] == current_entity:
                    current_tokens.append(token)
                else:
                    entities.append({
                        "text": " ".join(current_tokens),
                        "type": current_entity,
                        "start": i - len(current_tokens),
                        "end": i,
                        "tokens": current_tokens,
                    })
                    current_entity = None
                    current_tokens = []
            else:
                if current_entity:
                    entities.append({
                        "text": " ".join(current_tokens),
                        "type": current_entity,
                        "start": i - len(current_tokens),
                        "end": i,
                        "tokens": current_tokens,
                    })
                current_entity = None
                current_tokens = []

        if current_entity:
            entities.append({
                "text": " ".join(current_tokens),
                "type": current_entity,
                "start": len(tokens) - len(current_tokens),
                "end": len(tokens),
                "tokens": current_tokens,
            })

        return entities

    def read_stream(self) -> Iterator[Dict[str, Any]]:
        """Stream NER records from IOB file.

        Yields:
            Dictionary with tokens, tags, and entities
        """
        tokens = []
        tags = []
        sentence_id = 0

        with open(self.path, "r", encoding="utf-8") as f:
            if self.has_header:
                f.readline()

            for line in f:
                parsed = self._parse_token_tag(line)

                if parsed is None:
                    if tokens:
                        sentence_id += 1
                        yield {
                            "id": sentence_id,
                            "tokens": tokens,
                            "tags": tags,
                            "entities": self._group_entities(tokens, tags),
                            "text": " ".join(tokens),
                        }
                        tokens = []
                        tags = []
                else:
                    token, tag = parsed
                    tokens.append(token)
                    tags.append(tag)

            if tokens:
                sentence_id += 1
                yield {
                    "id": sentence_id,
                    "tokens": tokens,
                    "tags": tags,
                    "entities": self._group_entities(tokens, tags),
                    "text": " ".join(tokens),
                }

    def read_all(self) -> List[Dict[str, Any]]:
        """Read all NER records.

        Returns:
            List of all records
        """
        return list(self.read_stream())


class IOBWriter(WriterBase):
    """Writer for IOB/BIO formatted files."""

    def __init__(
        self,
        path: str,
        scheme: str = "iob2",
        delimiter: str = " ",
        include_tags: bool = True,
    ):
        """Initialize the IOB writer.

        Args:
            path: path to output file
            scheme: tagging scheme ('iob1' or 'iob2')
            delimiter: token/tag separator
            include_tags: whether to include tags in output
        """
        super().__init__()
        self.path = Path(path)
        self.scheme = scheme.lower()
        self.delimiter = delimiter
        self.include_tags = include_tags
        self._file = None
        self._record_count = 0

    def write_stream(self, records: List[Dict[str, Any]]) -> None:
        """Write NER records to IOB format.

        Args:
            records: list of records with 'tokens' and 'tags' fields
        """
        for record in records:
            tokens = record.get("tokens", [])
            tags = record.get("tags", [])

            if not tokens:
                self._file.write("\n")
                continue

            for i, token in enumerate(tokens):
                if self.include_tags and i < len(tags):
                    tag = tags[i]
                else:
                    tag = "O"

                self._file.write(f"{token}{self.delimiter}{tag}\n")
                self._record_count += 1

            self._file.write("\n")

    def __enter__(self):
        """Context manager entry."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._file = open(self.path, "w", encoding="utf-8")
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        if self._file:
            self._file.close()
        return False


def iob_to_alpaca(
    input_path: str,
    output_path: str,
    include_entities: bool = True,
) -> Dict[str, Any]:
    """Convert IOB NER data to Alpaca format.

    Args:
        input_path: path to IOB file
        output_path: path to output Alpaca JSON file
        include_entities: whether to include entity information

    Returns:
        dictionary with conversion statistics
    """
    import json

    reader = IOBReader(input_path)
    records = reader.read_all()

    alpaca_records = []
    for record in records:
        text = record.get("text", " ".join(record.get("tokens", [])))
        entities = record.get("entities", [])

        if include_entities and entities:
            entity_str = ", ".join([
                f"{e['type']}: {e['text']}" for e in entities
            ])
            instruction = f"Extract named entities from this text:"
            output = json.dumps(entities)
        else:
            instruction = f"Perform named entity recognition on this text:"
            output = json.dumps({
                "entities": entities,
                "tags": record.get("tags", []),
            })

        alpaca_records.append({
            "instruction": instruction,
            "input": text,
            "output": output,
        })

    output_p = Path(output_path)
    output_p.parent.mkdir(parents=True, exist_ok=True)
    with open(output_p, "w", encoding="utf-8") as f:
        json.dump(alpaca_records, f, ensure_ascii=False, indent=2)

    return {"converted": len(alpaca_records), "output_file": str(output_p)}


def alpaca_to_iob(
    input_path: str,
    output_path: str,
    scheme: str = "iob2",
) -> Dict[str, Any]:
    """Convert Alpaca NER data to IOB format.

    Args:
        input_path: path to Alpaca JSON file
        output_path: path to output IOB file
        scheme: tagging scheme ('iob1' or 'iob2')

    Returns:
        dictionary with conversion statistics
    """
    import json

    with open(input_path, "r", encoding="utf-8") as f:
        records = json.load(f)

    writer = IOBWriter(output_path, scheme=scheme)

    with writer:
        for record in records:
            tokens = record.get("input", "").split()
            entities_json = record.get("output", "{}")

            try:
                entities = json.loads(entities_json)
            except json.JSONDecodeError:
                entities = []

            tags = ["O"] * len(tokens)

            if isinstance(entities, list):
                for entity in entities:
                    if isinstance(entity, dict) and "start" in entity and "end" in entity:
                        start = entity["start"]
                        end = entity["end"]
                        entity_type = entity.get("type", "ENT")
                        for i in range(start, min(end, len(tags))):
                            if i == start:
                                tags[i] = f"B-{entity_type}"
                            else:
                                tags[i] = f"I-{entity_type}"

            writer.write_stream([{"tokens": tokens, "tags": tags}])

    return {"converted": len(records), "output_file": str(output_path)}


def iob_to_sharegpt(
    input_path: str,
    output_path: str,
) -> Dict[str, Any]:
    """Convert IOB NER data to ShareGPT format.

    Args:
        input_path: path to IOB file
        output_path: path to output ShareGPT JSONL file

    Returns:
        dictionary with conversion statistics
    """
    import json

    reader = IOBReader(input_path)
    records = reader.read_all()

    output_p = Path(output_path)
    output_p.parent.mkdir(parents=True, exist_ok=True)

    count = 0
    with open(output_p, "w", encoding="utf-8") as f:
        for record in records:
            text = record.get("text", "")
            entities = record.get("entities", [])

            conversations = [
                {"from": "human", "value": f"Extract named entities from: {text}"},
                {"from": "gpt", "value": json.dumps(entities, ensure_ascii=False)},
            ]

            f.write(json.dumps({
                "conversations": conversations,
                "system": "You are a named entity recognition assistant.",
            }, ensure_ascii=False) + "\n")
            count += 1

    return {"converted": count, "output_file": str(output_p)}
