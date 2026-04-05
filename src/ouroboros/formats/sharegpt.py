"""
ShareGPT format adapter for Ouroboros.

ShareGPT is a JSONL-based multi-turn conversation format
used by many chat datasets.
"""

import json
from typing import Dict, Any, List, Iterator, Optional, Union
from pathlib import Path

from ouroboros.core.adapter import ReaderBase, WriterBase
from ouroboros.core.labels import ShareGPTRecord, Message, Conversation


class ShareGPTReader(ReaderBase):
    """Reader for ShareGPT format datasets.

    ShareGPT format is JSONL where each line is a JSON object with:
    - conversations: list of message objects with "from" and "value" fields
    - Optional: system, model, temperature
    """

    @property
    def format_name(self) -> str:
        return "sharegpt"

    def _find_data_files(self) -> List[Path]:
        """Find ShareGPT data files in the dataset directory."""
        if self.path.is_file():
            return [self.path]

        candidates = [
            self.path / "conversations.jsonl",
            self.path / "train.jsonl",
            self.path / "val.jsonl",
            self.path / "sharegpt.jsonl",
        ]

        result = []
        for candidate in candidates:
            if candidate.exists():
                result.append(candidate)

        if not result:
            result = list(self.path.glob("*.jsonl"))

        return result

    def read_stream(self) -> Iterator[Dict[str, Any]]:
        """Read ShareGPT data as a stream of records.

        Yields:
            Dictionary with conversations and optional metadata
        """
        data_files = self._find_data_files()
        if not data_files:
            raise FileNotFoundError(f"No ShareGPT data file found in {self.path}")

        record_id = 0
        for data_file in data_files:
            with open(data_file, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue

                    try:
                        data = json.loads(line)
                    except json.JSONDecodeError:
                        continue

                    record = {
                        'id': data.get('id', record_id),
                        'conversations': data.get('conversations', []),
                    }

                    if 'system' in data:
                        record['system'] = data['system']
                    if 'model' in data:
                        record['model'] = data['model']
                    if 'temperature' in data:
                        record['temperature'] = data['temperature']

                    if not record['conversations']:
                        continue

                    yield record
                    record_id += 1


class ShareGPTWriter(WriterBase):
    """Writer for ShareGPT format datasets.

    Writes records in ShareGPT JSONL format (one JSON object per line).
    """

    def __init__(
        self,
        path: str,
        output_file: str = "conversations.jsonl",
        **options
    ):
        """Initialize ShareGPT writer.

        Args:
            path: output directory path
            output_file: name of the output JSONL file
            **options: additional options
        """
        super().__init__(path, **options)
        self.output_file = output_file
        self._output_handle = None

    def setup(self) -> None:
        """Create output directory and file."""
        super().setup()
        self.path = Path(self.path)
        self.path.mkdir(parents=True, exist_ok=True)
        self._output_path = self.path / self.output_file
        self._output_handle = open(self._output_path, 'w', encoding='utf-8')

    def write_stream(self, records: Iterator[Dict[str, Any]]) -> None:
        """Write records as ShareGPT JSONL format.

        Args:
            records: iterator of sample dictionaries
        """
        for record in records:
            conversations = record.get('conversations', [])

            output_record = {
                'conversations': conversations,
            }

            if 'system' in record:
                output_record['system'] = record['system']
            if 'model' in record:
                output_record['model'] = record['model']
            if 'temperature' in record:
                output_record['temperature'] = record['temperature']

            self._output_handle.write(json.dumps(output_record, ensure_ascii=False) + '\n')

    def close(self) -> None:
        """Close the output file."""
        if self._output_handle:
            self._output_handle.close()
            self._output_handle = None


def flatten_conversation(
    input_path: str,
    output_path: str,
) -> Dict[str, Any]:
    """Flatten multi-turn conversations to single-turn pairs.

    Splits multi-turn conversations into separate instruction-response pairs.

    Args:
        input_path: path to ShareGPT JSONL file
        output_path: path to output Alpaca JSON file

    Returns:
        conversion statistics
    """
    from ouroboros.formats.alpaca import AlpacaWriter

    input_p = Path(input_path)
    output_p = Path(output_path)

    reader = ShareGPTReader(input_p)
    writer = AlpacaWriter(str(output_p.parent), output_file=output_p.name)

    count = 0
    with writer:
        for record in reader.read_stream():
            conversations = record.get('conversations', [])

            if len(conversations) < 2:
                continue

            system = record.get('system', '')
            context = []

            for i in range(0, len(conversations) - 1, 2):
                if i + 1 >= len(conversations):
                    break

                human_msg = conversations[i]
                gpt_msg = conversations[i + 1]

                if isinstance(human_msg, dict):
                    human_role = human_msg.get('from', human_msg.get('role', ''))
                    human_value = human_msg.get('value', human_msg.get('content', ''))
                else:
                    human_role = getattr(human_msg, 'role', '')
                    human_value = getattr(human_msg, 'content', '')

                if isinstance(gpt_msg, dict):
                    gpt_value = gpt_msg.get('value', gpt_msg.get('content', ''))
                else:
                    gpt_value = getattr(gpt_msg, 'content', '')

                if human_role != 'human':
                    continue

                instruction = human_value
                if context:
                    instruction = system + '\n\n' + '\n\n'.join(context) + '\n\n' + instruction
                elif system:
                    instruction = system + '\n\n' + instruction

                writer.write_stream([{
                    'instruction': instruction,
                    'input': '',
                    'output': gpt_value,
                }])

                context.append(human_value)
                context.append(gpt_value)
                count += 1

    return {'converted': count, 'output_file': str(output_p)}


def merge_conversations(
    input_paths: List[str],
    output_path: str,
) -> Dict[str, Any]:
    """Merge multiple ShareGPT files into one.

    Args:
        input_paths: list of paths to ShareGPT JSONL files
        output_path: path to output merged JSONL file

    Returns:
        merge statistics
    """
    output_p = Path(output_path)
    writer = ShareGPTWriter(str(output_p.parent), output_file=output_p.name)

    count = 0
    with writer:
        for input_path in input_paths:
            reader = ShareGPTReader(Path(input_path))
            for record in reader.read_stream():
                writer.write_stream([record])
                count += 1

    return {'merged': count, 'output_file': str(output_p)}
