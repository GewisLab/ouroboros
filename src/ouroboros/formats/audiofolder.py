"""
AudioFolder format adapter for Ouroboros.

Provides read support for audio folder structures where subdirectories
are used as class labels.
"""

import os
from typing import Dict, Any, List, Iterator, Optional
from pathlib import Path

from ouroboros.core.adapter import ReaderBase, WriterBase


AUDIO_EXTENSIONS = {
    ".mp3", ".wav", ".flac", ".ogg", ".m4a", ".aac",
    ".wma", ".aiff", ".opus", ".webm", ".ac3", ".ape",
    ".mp2", ".mpc", ".oga", ".mid", ".ami", ".ogg",
}


class AudioFolderReader(ReaderBase):
    """Reader for audio folder structure.

    AudioFolder expects a directory structure where:
    - Each subdirectory represents a class label
    - Audio files in each subdirectory belong to that class

    Example:
        dataset/
            speech/
                audio1.mp3
                audio2.mp3
            music/
                audio3.mp3
                audio4.mp3
    """

    def __init__(
        self,
        path: str,
        recursive: bool = False,
        extensions: Optional[List[str]] = None,
    ):
        """Initialize the AudioFolder reader.

        Args:
            path: path to the audio folder dataset
            recursive: whether to scan subdirectories recursively
            extensions: list of audio extensions to include (None = all supported)
        """
        super().__init__()
        self.path = Path(path)
        self.recursive = recursive
        self.extensions = extensions or list(AUDIO_EXTENSIONS)
        if self.extensions and not self.extensions[0].startswith("."):
            self.extensions = ["." + ext.lstrip(".") for ext in self.extensions]

    def _is_audio(self, filename: str) -> bool:
        """Check if file is an audio file based on extension."""
        ext = Path(filename).suffix.lower()
        return ext in self.extensions

    def _scan_folder(self) -> List[tuple]:
        """Scan folder and return list of (filepath, label) tuples.

        Returns:
            list of (audio_path, label) tuples
        """
        samples = []

        if self.recursive:
            for root, dirs, files in os.walk(self.path):
                root_path = Path(root)
                label = root_path.relative_to(self.path).parts[-1] if root_path != self.path else ""

                for file in files:
                    if self._is_audio(file):
                        samples.append((root_path / file, label if label else "default"))
        else:
            for item in self.path.iterdir():
                if item.is_dir():
                    label = item.name
                    for file in item.iterdir():
                        if file.is_file() and self._is_audio(file.name):
                            samples.append((file, label))
                elif item.is_file() and self._is_audio(item.name):
                    samples.append((item, "default"))

        return samples

    def read_stream(self) -> Iterator[Dict[str, Any]]:
        """Stream audio records from the folder.

        Yields:
            Dictionary with audio path and label
        """
        samples = self._scan_folder()

        for idx, (audio_path, label) in enumerate(samples):
            yield {
                "id": idx,
                "audio": str(audio_path),
                "label": label,
                "relative_path": str(audio_path.relative_to(self.path)),
            }

    def read_all(self) -> List[Dict[str, Any]]:
        """Read all audio records.

        Returns:
            List of all audio records
        """
        return list(self.read_stream())

    def get_classes(self) -> List[str]:
        """Get list of unique class labels.

        Returns:
            sorted list of class names
        """
        samples = self._scan_folder()
        return sorted(set(label for _, label in samples))


class AudioFolderWriter(WriterBase):
    """Writer for audio folder structure."""

    def __init__(
        self,
        path: str,
        create_dirs: bool = True,
    ):
        """Initialize the AudioFolder writer.

        Args:
            path: path to output directory
            create_dirs: whether to create class directories automatically
        """
        super().__init__()
        self.path = Path(path)
        self.create_dirs = create_dirs
        self._record_count = 0

    def write_stream(self, records: List[Dict[str, Any]]) -> None:
        """Write audio records to folder structure.

        Args:
            records: list of audio records with 'audio' and 'label' fields
        """
        for record in records:
            audio_path = record.get("audio", "")
            label = record.get("label", "default")

            if not audio_path:
                continue

            src_path = Path(audio_path)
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


def audiofolder_to_alpaca(
    input_path: str,
    output_path: str,
    recursive: bool = False,
) -> Dict[str, Any]:
    """Convert AudioFolder to Alpaca format.

    Args:
        input_path: path to AudioFolder dataset
        output_path: path to output Alpaca JSON file
        recursive: whether to scan subdirectories recursively

    Returns:
        dictionary with conversion statistics
    """
    import json

    reader = AudioFolderReader(input_path, recursive=recursive)
    records = reader.read_all()

    alpaca_records = []
    for record in records:
        alpaca_records.append({
            "instruction": f"Classify this audio into one of the following categories: {', '.join(reader.get_classes())}",
            "input": f"Audio: {record['relative_path']}",
            "output": record["label"],
        })

    output_p = Path(output_path)
    output_p.parent.mkdir(parents=True, exist_ok=True)
    with open(output_p, "w", encoding="utf-8") as f:
        json.dump(alpaca_records, f, ensure_ascii=False, indent=2)

    return {"converted": len(alpaca_records), "output_file": str(output_p)}


def audiofolder_to_sharegpt(
    input_path: str,
    output_path: str,
    recursive: bool = False,
) -> Dict[str, Any]:
    """Convert AudioFolder to ShareGPT format.

    Args:
        input_path: path to AudioFolder dataset
        output_path: path to output ShareGPT JSONL file
        recursive: whether to scan subdirectories recursively

    Returns:
        dictionary with conversion statistics
    """
    import json

    reader = AudioFolderReader(input_path, recursive=recursive)
    records = reader.read_all()

    output_p = Path(output_path)
    output_p.parent.mkdir(parents=True, exist_ok=True)

    count = 0
    with open(output_p, "w", encoding="utf-8") as f:
        for record in records:
            sharegpt_record = {
                "conversations": [
                    {"from": "human", "value": f"Classify this audio: {record['relative_path']}"},
                    {"from": "gpt", "value": record["label"]},
                ]
            }
            f.write(json.dumps(sharegpt_record, ensure_ascii=False) + "\n")
            count += 1

    return {"converted": count, "output_file": str(output_p)}
