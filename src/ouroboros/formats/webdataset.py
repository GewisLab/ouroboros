"""
WebDataset format adapter for Ouroboros.

Provides streaming read support for WebDataset TAR format.
WebDataset is widely used for large-scale web datasets.
"""

import io
import tarfile
import json
from typing import Dict, Any, List, Iterator, Optional, Callable
from pathlib import Path

from ouroboros.core.adapter import ReaderBase, WriterBase


IMAGE_EXTENSIONS = [
    "jpg", "jpeg", "png", "gif", "bmp", "webp", "tif", "tiff",
    "blp", "dib", "dcx", "dds", "ico", "im", "j2k", "jpc", "jpf",
    "jpx", "mcida", "pcx", "ppm", "sgi", "ras", "tga", "xbm", "xpm",
]

AUDIO_EXTENSIONS = [
    "mp3", "wav", "flac", "ogg", "m4a", "aac", "wma", "aiff",
    "opus", "webm", "ac3", "ape", "mp2", "mpc", "oga", "mid",
]

VIDEO_EXTENSIONS = [
    "mp4", "avi", "mkv", "mov", "wmv", "flv", "webm", "mpeg",
    "mpg", "m4v", "3gp", "ogv", "ts", "mts", "m2ts", "vob",
]


class WebDatasetReader(ReaderBase):
    """Reader for WebDataset TAR format.

    WebDataset stores data as TAR archives with keys for each sample.
    Each sample may contain multiple files with the same key but different extensions.
    """

    def __init__(
        self,
        path: str,
        extensions: Optional[List[str]] = None,
        decode_images: bool = False,
        decode_audio: bool = False,
    ):
        """Initialize the WebDataset reader.

        Args:
            path: path to the WebDataset TAR file or directory containing TAR files
            extensions: list of file extensions to extract (None = all)
            decode_images: whether to decode images to bytes
            decode_audio: whether to decode audio to bytes
        """
        super().__init__()
        self.path = Path(path)
        self.extensions = extensions
        self.decode_images = decode_images
        self.decode_audio = decode_audio

    def _get_tar_files(self) -> List[Path]:
        """Get list of TAR files to read."""
        if self.path.is_file() and self.path.suffix == ".tar":
            return [self.path]
        elif self.path.is_dir():
            return sorted(self.path.glob("*.tar")) + sorted(self.path.glob("*.tar.gz"))
        return []

    def _extract_key(self, filename: str) -> tuple:
        """Extract key and extension from filename.

        Args:
            filename: name of the file in the archive

        Returns:
            tuple of (key, extension)
        """
        if "." in filename:
            parts = filename.rsplit(".", 1)
            return parts[0], parts[1].lower()
        return filename, ""

    def _is_image(self, ext: str) -> bool:
        """Check if extension is an image."""
        return ext in IMAGE_EXTENSIONS

    def _is_audio(self, ext: str) -> bool:
        """Check if extension is audio."""
        return ext in AUDIO_EXTENSIONS

    def _is_video(self, ext: str) -> bool:
        """Check if extension is video."""
        return ext in VIDEO_EXTENSIONS

    def _read_tar_stream(self, tar_path: Path) -> Iterator[Dict[str, Any]]:
        """Read a single TAR file as a stream of records.

        Args:
            tar_path: path to the TAR file

        Yields:
            Dictionary representing each sample
        """
        with tarfile.open(tar_path, "r:*") as tar:
            current_sample = {}
            current_key = None

            for member in tar:
                if not member.isfile():
                    continue

                key, ext = self._extract_key(member.name)

                if current_key is not None and key != current_key:
                    yield current_sample
                    current_sample = {}

                current_key = key
                ext = ext.lower()

                if self.extensions is not None and ext not in self.extensions:
                    continue

                content = tar.extractfile(member)
                if content is None:
                    continue

                data = content.read()

                if self._is_image(ext):
                    if self.decode_images:
                        current_sample[ext] = data
                    else:
                        current_sample["__image__." + ext] = data
                    current_sample["__image_key__"] = key
                elif self._is_audio(ext):
                    if self.decode_audio:
                        current_sample[ext] = data
                    else:
                        current_sample["__audio__." + ext] = data
                    current_sample["__audio_key__"] = key
                elif self._is_video(ext):
                    current_sample["__video__." + ext] = data
                    current_sample["__video_key__"] = key
                elif ext in ["cls", "class", "label"]:
                    try:
                        current_sample["__label__"] = int(data.decode("utf-8").strip())
                    except (ValueError, UnicodeDecodeError):
                        current_sample["__label__"] = data.decode("utf-8").strip()
                elif ext in ["txt", "text"]:
                    current_sample["__text__"] = data.decode("utf-8")
                elif ext == "json":
                    try:
                        current_sample["__json__"] = json.loads(data.decode("utf-8"))
                    except json.JSONDecodeError:
                        current_sample["__json__"] = data.decode("utf-8")
                elif ext == "seq":
                    current_sample["__seq__"] = data.decode("utf-8").strip().split()
                else:
                    current_sample[member.name] = data

            if current_key is not None and current_sample:
                yield current_sample

    def read_stream(self) -> Iterator[Dict[str, Any]]:
        """Stream records from WebDataset.

        Yields:
            Dictionary representing each sample
        """
        tar_files = self._get_tar_files()
        if not tar_files:
            raise FileNotFoundError(f"No TAR files found in {self.path}")

        for tar_path in tar_files:
            yield from self._read_tar_stream(tar_path)

    def read_all(self) -> List[Dict[str, Any]]:
        """Read all records from WebDataset.

        Returns:
            List of all samples
        """
        return list(self.read_stream())


class WebDatasetWriter(WriterBase):
    """Writer for WebDataset TAR format."""

    def __init__(
        self,
        path: str,
        sample_rate: int = 100,
        max_size: int = 10 * 1024 * 1024 * 1024,
    ):
        """Initialize the WebDataset writer.

        Args:
            path: path to output TAR file
            sample_rate: number of samples per TAR shard
            max_size: maximum size of each TAR shard in bytes
        """
        super().__init__()
        self.path = Path(path)
        self.sample_rate = sample_rate
        self.max_size = max_size
        self._tar_file = None
        self._sample_count = 0
        self._shard_index = 0

    def _get_shard_path(self) -> Path:
        """Get path for current shard."""
        return self.path.parent / f"{self.path.stem}-{self._shard_index:05d}.tar"

    def _open_tar(self) -> None:
        """Open a new TAR file for writing."""
        shard_path = self._get_shard_path()
        self._tar_file = tarfile.open(shard_path, "w")
        self._sample_count = 0

    def _close_tar(self) -> None:
        """Close current TAR file."""
        if self._tar_file:
            self._tar_file.close()
            self._tar_file = None

    def write_stream(self, records: List[Dict[str, Any]]) -> None:
        """Write records to WebDataset.

        Args:
            records: list of sample dictionaries to write
        """
        if self._tar_file is None:
            self._open_tar()

        for record in records:
            key = record.get("__key__", str(self._sample_count))

            for field, value in record.items():
                if field.startswith("__") and field.endswith("__"):
                    continue

                if isinstance(value, bytes):
                    ext = field.rsplit(".", 1)[-1] if "." in field else "bin"
                    tarinfo = tarfile.TarInfo(name=f"{key}.{ext}")
                    tarinfo.size = len(value)
                    self._tar_file.addfile(tarinfo, io.BytesIO(value))
                elif isinstance(value, str):
                    data = value.encode("utf-8")
                    tarinfo = tarfile.TarInfo(name=f"{key}.txt")
                    tarinfo.size = len(data)
                    self._tar_file.addfile(tarinfo, io.BytesIO(data))

            if "__json__" in record and isinstance(record["__json__"], dict):
                json_data = json.dumps(record["__json__"]).encode("utf-8")
                tarinfo = tarfile.TarInfo(name=f"{key}.json")
                tarinfo.size = len(json_data)
                self._tar_file.addfile(tarinfo, io.BytesIO(json_data))

            self._sample_count += 1

            if self._sample_count >= self.sample_rate:
                self._close_tar()
                self._shard_index += 1
                self._open_tar()

    def __enter__(self):
        """Context manager entry."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._open_tar()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self._close_tar()
        return False


def webdataset_to_alpaca(
    input_path: str,
    output_path: str,
    text_field: str = "__text__",
) -> Dict[str, Any]:
    """Convert WebDataset to Alpaca format.

    Args:
        input_path: path to WebDataset TAR file
        output_path: path to output Alpaca JSON file
        text_field: field name containing the text

    Returns:
        dictionary with conversion statistics
    """
    import json

    reader = WebDatasetReader(input_path)
    records = reader.read_all()

    alpaca_records = []
    for record in records:
        text = record.get(text_field, "")
        if text:
            alpaca_records.append({
                "instruction": "Process the following text:",
                "input": text,
                "output": "",
            })

    output_p = Path(output_path)
    output_p.parent.mkdir(parents=True, exist_ok=True)
    with open(output_p, "w", encoding="utf-8") as f:
        json.dump(alpaca_records, f, ensure_ascii=False, indent=2)

    return {"converted": len(alpaca_records), "output_file": str(output_p)}


def webdataset_to_sharegpt(
    input_path: str,
    output_path: str,
    text_field: str = "__text__",
) -> Dict[str, Any]:
    """Convert WebDataset to ShareGPT format.

    Args:
        input_path: path to WebDataset TAR file
        output_path: path to output ShareGPT JSONL file
        text_field: field name containing the text

    Returns:
        dictionary with conversion statistics
    """
    import json

    reader = WebDatasetReader(input_path)
    records = reader.read_all()

    output_p = Path(output_path)
    output_p.parent.mkdir(parents=True, exist_ok=True)

    count = 0
    with open(output_p, "w", encoding="utf-8") as f:
        for record in records:
            text = record.get(text_field, "")
            if text:
                sharegpt_record = {
                    "conversations": [
                        {"from": "human", "value": text},
                        {"from": "gpt", "value": ""},
                    ]
                }
                f.write(json.dumps(sharegpt_record, ensure_ascii=False) + "\n")
                count += 1

    return {"converted": count, "output_file": str(output_p)}
