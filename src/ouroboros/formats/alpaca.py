"""
Alpaca format adapter for Ouroboros.

Alpaca is a JSON-based instruction tuning format widely used
for fine-tuning large language models.
"""

import json
from typing import Dict, Any, List, Iterator, Optional
from pathlib import Path

from ouroboros.core.adapter import ReaderBase, WriterBase
from ouroboros.core.labels import AlpacaRecord, SFTRecord


class AlpacaReader(ReaderBase):
    """Reader for Alpaca format datasets.

    Alpaca format is a JSON array where each element contains:
    - instruction: the task instruction
    - input: optional additional context
    - output: the expected response
    """

    @property
    def format_name(self) -> str:
        return "alpaca"

    def _find_data_file(self) -> Optional[Path]:
        """Find the Alpaca data file in the dataset directory."""
        if self.path.is_file():
            return self.path

        candidates = [
            self.path / "data.json",
            self.path / "train.json",
            self.path / "val.json",
            self.path / "alpaca_data.json",
        ]

        for candidate in candidates:
            if candidate.exists():
                return candidate

        json_files = list(self.path.glob("*.json"))
        if json_files:
            return json_files[0]

        return None

    def read_stream(self) -> Iterator[Dict[str, Any]]:
        """Read Alpaca data as a stream of records.

        Yields:
            Dictionary with id, instruction, input, output
        """
        data_file = self._find_data_file()
        if data_file is None:
            raise FileNotFoundError(f"No Alpaca data file found in {self.path}")

        with open(data_file, 'r', encoding='utf-8') as f:
            data = json.load(f)

        if not isinstance(data, list):
            data = [data]

        for idx, item in enumerate(data):
            record = {
                'id': item.get('id', idx),
                'instruction': item.get('instruction', ''),
                'input': item.get('input', ''),
                'output': item.get('output', ''),
            }

            if not record['instruction']:
                continue

            yield record


class AlpacaWriter(WriterBase):
    """Writer for Alpaca format datasets.

    Writes records in Alpaca JSON format.
    """

    def __init__(
        self,
        path: str,
        output_file: str = "alpaca_data.json",
        **options
    ):
        """Initialize Alpaca writer.

        Args:
            path: output directory path
            output_file: name of the output JSON file
            **options: additional options
        """
        super().__init__(path, **options)
        self.output_file = output_file
        self._records: List[Dict[str, Any]] = []

    def setup(self) -> None:
        """Create output directory."""
        super().setup()
        self.path = Path(self.path)
        self.path.mkdir(parents=True, exist_ok=True)

    def write_stream(self, records: Iterator[Dict[str, Any]]) -> None:
        """Write records as Alpaca format.

        Args:
            records: iterator of sample dictionaries
        """
        for record in records:
            self._records.append({
                'instruction': record.get('instruction', ''),
                'input': record.get('input', ''),
                'output': record.get('output', ''),
            })

    def close(self) -> None:
        """Write the Alpaca JSON file."""
        output_path = self.path / self.output_file
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(self._records, f, indent=2, ensure_ascii=False)


def alpaca_to_sharegpt(
    input_path: str,
    output_path: str,
) -> Dict[str, Any]:
    """Convert Alpaca format to ShareGPT format.

    Args:
        input_path: path to Alpaca JSON file
        output_path: path to output ShareGPT JSONL file

    Returns:
        conversion statistics
    """
    from ouroboros.formats.sharegpt import ShareGPTWriter

    input_p = Path(input_path)
    output_p = Path(output_path)

    reader = AlpacaReader(input_p)
    writer = ShareGPTWriter(str(output_p))

    count = 0
    with writer:
        for record in reader.read_stream():
            sharegpt_record = {
                'conversations': [
                    {'from': 'human', 'value': record['instruction']},
                    {'from': 'gpt', 'value': record['output']},
                ]
            }
            if record.get('input'):
                sharegpt_record['conversations'][0]['value'] = (
                    record['instruction'] + '\n\n' + record['input']
                )
            writer.write_stream([sharegpt_record])
            count += 1

    return {'converted': count, 'output_file': str(output_p)}


def sharegpt_to_alpaca(
    input_path: str,
    output_path: str,
) -> Dict[str, Any]:
    """Convert ShareGPT format to Alpaca format.

    Args:
        input_path: path to ShareGPT JSONL file
        output_path: path to output Alpaca JSON file

    Returns:
        conversion statistics
    """
    from ouroboros.formats.sharegpt import ShareGPTReader
    from ouroboros.formats.alpaca import AlpacaWriter

    input_p = Path(input_path)
    output_p = Path(output_path)

    reader = ShareGPTReader(input_p)
    writer = AlpacaWriter(str(output_p.parent), output_file=output_p.name)

    count = 0
    with writer:
        for record in reader.read_stream():
            conversations = record.get('conversations', [])

            instruction = ''
            response = ''

            for conv in conversations:
                if isinstance(conv, dict):
                    role = conv.get('from', conv.get('role', ''))
                    value = conv.get('value', conv.get('content', ''))
                else:
                    role = getattr(conv, 'role', '')
                    value = getattr(conv, 'content', '')

                if role == 'human':
                    instruction = value
                elif role == 'gpt':
                    response = value

            if instruction and response:
                writer.write_stream([{
                    'instruction': instruction,
                    'input': '',
                    'output': response,
                }])
                count += 1

    return {'converted': count, 'output_file': str(output_p)}
