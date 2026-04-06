"""
Conversion engine for Ouroboros.

Provides the main conversion functionality using the core and formats modules.
"""

import json
import logging
from pathlib import Path
from typing import Dict, Any, List, Optional, Union, Callable, Tuple
import yaml

from ouroboros.core import Pipeline, create_pipeline


logger = logging.getLogger(__name__)


class FormatDetector:
    """两层格式检测机制 - 启发式 + 验证

    解决纯启发式检测的误判问题（如 annotations.json 可能是 Alpaca 或 COCO）。

    置信度阈值：
    - >= 0.9: 高置信度，直接使用
    - 0.5 ~ 0.9: 中置信度，发出警告
    - < 0.5: 低置信度，要求用户明确指定格式

    Usage:
        detector = FormatDetector()
        fmt, confidence = detector.detect(Path("data.json"))
        if confidence < 0.5:
            raise ValueError(f"Cannot detect format, please specify explicitly")
    """

    def detect(self, path: Union[str, Path]) -> Tuple[str, float]:
        """检测格式并返回置信度

        Args:
            path: 文件或目录路径

        Returns:
            (format_name, confidence_score) 元组
        """
        path = Path(path)

        candidate = self._heuristic_detect(path)
        confidence = self._validate_format(path, candidate)

        if confidence < 0.5:
            logger.warning(
                f"Low confidence ({confidence:.2f}) for format '{candidate}' "
                f"on path '{path}'. Please specify format explicitly."
            )

        return candidate, confidence

    def _heuristic_detect(self, path: Path) -> str:
        """第一层：启发式快速检测"""
        if path.is_file():
            return self._detect_file(path)
        elif path.is_dir():
            return self._detect_dir(path)
        raise ValueError(f"Path does not exist: {path}")

    def _detect_file(self, path: Path) -> str:
        """检测文件格式"""
        suffix = path.suffix.lower()

        if suffix == ".json":
            return self._detect_json_file(path)
        elif suffix == ".xml":
            return "xml"
        elif suffix == ".parquet":
            return "parquet"
        elif suffix == ".csv":
            return "csv"
        elif suffix in [".txt", ".text"]:
            return "text"
        elif suffix in [".tar"]:
            return "webdataset"
        elif suffix in [".npy"]:
            return "numpy"
        elif suffix in [".h5", ".hdf5"]:
            return "hdf5"
        elif suffix == ".tfrecord":
            return "tfrecord"
        elif suffix in [".iob", ".bio"]:
            return "iob"

        return "unknown"

    def _detect_json_file(self, path: Path) -> str:
        """检测 JSON 文件类型"""
        name_lower = path.name.lower()

        if "_annotations.coco" in name_lower or "coco" in name_lower:
            return "coco"
        if "conversations" in name_lower or name_lower.endswith(".jsonl"):
            return "sharegpt"
        if "data.json" in name_lower or "alpaca" in name_lower:
            return "alpaca"

        return "alpaca"

    def _detect_dir(self, path: Path) -> str:
        """检测目录格式"""
        if (path / "labels").exists() or (path / "images").exists():
            txt_files = list(path.glob("**/*.txt"))
            if txt_files:
                return "yolo"

        tar_files = list(path.glob("*.tar")) + list(path.glob("*.tar.gz"))
        if tar_files:
            return "webdataset"

        json_files = list(path.glob("*.json"))
        for f in json_files:
            if "coco" in f.name.lower() or "annotation" in f.name.lower():
                return "coco"

        if (path / "_annotations.coco.json").exists():
            return "coco"

        if (path / "conversations.jsonl").exists():
            return "sharegpt"

        if (path / "data.json").exists() or (path / "alpaca_data.json").exists():
            return "alpaca"

        parquet_files = list(path.glob("*.parquet"))
        if parquet_files:
            return "parquet"

        csv_files = list(path.glob("*.csv"))
        if csv_files:
            return "csv"

        text_files = list(path.glob("*.txt"))
        if text_files:
            return "text"

        xml_files = list(path.glob("*.xml"))
        if xml_files:
            return "xml"

        subdirs = [d for d in path.iterdir() if d.is_dir()]
        if subdirs:
            sample_subdir = subdirs[0]
            image_files = (
                list(sample_subdir.glob("*.jpg")) +
                list(sample_subdir.glob("*.png")) +
                list(sample_subdir.glob("*.jpeg"))
            )
            if image_files:
                return "imagefolder"
            audio_files = (
                list(sample_subdir.glob("*.mp3")) +
                list(sample_subdir.glob("*.wav")) +
                list(sample_subdir.glob("*.flac"))
            )
            if audio_files:
                return "audiofolder"

        return "unknown"

    def _validate_format(self, path: Path, format_name: str) -> float:
        """第二层：验证检测结果，返回置信度 0.0 ~ 1.0"""
        validators = {
            'coco': self._validate_coco,
            'yolo': self._validate_yolo,
            'alpaca': self._validate_alpaca,
            'sharegpt': self._validate_sharegpt,
        }

        validator = validators.get(format_name)
        if not validator:
            return 0.5

        return validator(path)

    def _validate_coco(self, path: Path) -> float:
        """验证是否为真正的 COCO 格式"""
        try:
            if path.is_dir():
                path = path / "_annotations.coco.json"
                if not path.exists():
                    path = path.parent / "annotations.coco.json"

            if not path.exists():
                return 0.0

            with open(path, 'r', encoding='utf-8') as f:
                data = json.load(f)

            score = 0.0

            if 'images' in data:
                score += 0.3
            if 'annotations' in data:
                score += 0.3
            if 'categories' in data:
                score += 0.3

            if score >= 0.9:
                image_ids = {img['id'] for img in data['images']}
                ann_image_ids = {ann['image_id'] for ann in data['annotations']}
                if ann_image_ids.issubset(image_ids):
                    score = min(score + 0.1, 1.0)

            return score
        except Exception:
            return 0.0

    def _validate_yolo(self, path: Path) -> float:
        """验证是否为真正的 YOLO 格式"""
        try:
            if path.is_file():
                path = path.parent

            names_file = path / "obj.names"
            if not names_file.exists():
                data_yaml = path / "data.yaml"
                if not data_yaml.exists():
                    return 0.1

            txt_files = list(path.glob("**/*.txt"))
            if not txt_files:
                return 0.1

            label_patterns = ["/labels/", "/labels\\"]
            has_labels_dir = any(
                any(p in str(f) for p in label_patterns)
                for f in txt_files[:10]
            )

            if has_labels_dir:
                return 0.9
            return 0.6
        except Exception:
            return 0.0

    def _validate_alpaca(self, path: Path) -> float:
        """验证是否为真正的 Alpaca 格式"""
        try:
            if path.is_dir():
                for candidate in ["data.json", "alpaca_data.json"]:
                    candidate_path = path / candidate
                    if candidate_path.exists():
                        path = candidate_path
                        break

            with open(path, 'r', encoding='utf-8') as f:
                data = json.load(f)

            if not isinstance(data, list):
                return 0.0

            if not data:
                return 0.5

            required_fields = {'instruction', 'output'}
            sample = data[0] if data else {}

            if isinstance(sample, dict):
                field_count = len(set(sample.keys()) & required_fields)
                return 0.3 + 0.35 * field_count

            return 0.1
        except Exception:
            return 0.0

    def _validate_sharegpt(self, path: Path) -> float:
        """验证是否为真正的 ShareGPT 格式"""
        try:
            if path.is_dir():
                for candidate in ["conversations.jsonl", "train.jsonl", "sharegpt.jsonl"]:
                    candidate_path = path / candidate
                    if candidate_path.exists():
                        path = candidate_path
                        break

            with open(path, 'r', encoding='utf-8') as f:
                first_line = f.readline()

            if not first_line:
                return 0.0

            data = json.loads(first_line)

            if 'conversations' in data:
                return 0.9
            if 'messages' in data:
                return 0.7

            return 0.1
        except Exception:
            return 0.0


from ouroboros.formats import (
    COCOReader,
    COCOWriter,
    YOLOReader,
    YOLOWriter,
    CVATReader,
    CVATWriter,
    VOCReader,
    VOCWriter,
    AlpacaReader,
    AlpacaWriter,
    ShareGPTReader,
    ShareGPTWriter,
    ParquetReader,
    ParquetWriter,
    DatasetMerger,
    COCOMerger,
)
from ouroboros.formats.sql import SQLReader, SQLWriter
from ouroboros.formats.csv import CSVReader, CSVWriter
from ouroboros.formats.text import TextReader, TextWriter
from ouroboros.formats.webdataset import WebDatasetReader, WebDatasetWriter
from ouroboros.formats.imagefolder import ImageFolderReader, ImageFolderWriter
from ouroboros.formats.audiofolder import AudioFolderReader, AudioFolderWriter
from ouroboros.formats.xml import XMLReader, XMLWriter
from ouroboros.formats.numpy import NumpyReader, NumpyWriter
from ouroboros.formats.hdf5 import HDF5Reader, HDF5Writer
from ouroboros.formats.iob import IOBReader, IOBWriter
from ouroboros.formats.tfrecord import TFRecordReader, TFRecordWriter


class OuroborosEngine:
    """Main conversion engine for Ouroboros.

    Provides high-level conversion functionality with format auto-detection,
    category mapping, pipeline support, and dataset merging.
    """

    SUPPORTED_FORMATS = [
        "coco", "yolo", "cvat", "voc",
        "alpaca", "sharegpt", "parquet",
        "sql", "csv", "text",
        "webdataset", "imagefolder", "audiofolder", "xml",
        "numpy", "npy", "hdf5", "h5", "iob", "bio",
        "tfrecord",
    ]

    def __init__(self):
        """Initialize the engine."""
        self._format_readers = {
            "coco": COCOReader,
            "yolo": YOLOReader,
            "cvat": CVATReader,
            "voc": VOCReader,
            "alpaca": AlpacaReader,
            "sharegpt": ShareGPTReader,
            "parquet": ParquetReader,
            "sql": SQLReader,
            "csv": CSVReader,
            "text": TextReader,
            "webdataset": WebDatasetReader,
            "imagefolder": ImageFolderReader,
            "audiofolder": AudioFolderReader,
            "xml": XMLReader,
            "numpy": NumpyReader,
            "npy": NumpyReader,
            "hdf5": HDF5Reader,
            "h5": HDF5Reader,
            "iob": IOBReader,
            "bio": IOBReader,
            "tfrecord": TFRecordReader,
        }
        self._format_writers = {
            "coco": COCOWriter,
            "yolo": YOLOWriter,
            "cvat": CVATWriter,
            "voc": VOCWriter,
            "alpaca": AlpacaWriter,
            "sharegpt": ShareGPTWriter,
            "parquet": ParquetWriter,
            "sql": SQLWriter,
            "csv": CSVWriter,
            "text": TextWriter,
            "webdataset": WebDatasetWriter,
            "imagefolder": ImageFolderWriter,
            "audiofolder": AudioFolderWriter,
            "xml": XMLWriter,
            "numpy": NumpyWriter,
            "npy": NumpyWriter,
            "hdf5": HDF5Writer,
            "h5": HDF5Writer,
            "iob": IOBWriter,
            "bio": IOBWriter,
            "tfrecord": TFRecordWriter,
        }
        self._detector = FormatDetector()

    def _detect_format(self, path: Union[str, Path]) -> str:
        """Auto-detect format from directory/file structure with confidence.

        Args:
            path: path to the data source

        Returns:
            detected format name

        Raises:
            ValueError: if format cannot be detected with sufficient confidence
        """
        detected_format, confidence = self._detector.detect(path)

        if confidence < 0.5:
            raise ValueError(
                f"Cannot auto-detect format for '{path}' with sufficient confidence "
                f"(got {confidence:.2f}). Please specify --src-format explicitly."
            )

        logger.info(f"Detected format '{detected_format}' with confidence {confidence:.2f}")
        return detected_format

    def _load_cat_map(self, cat_map_path: Optional[Path]) -> Dict[int, int]:
        """Load category mapping from YAML file.

        Args:
            cat_map_path: path to the category mapping YAML file

        Returns:
            dictionary mapping old category IDs to new ones
        """
        if cat_map_path is None:
            return {}

        with open(cat_map_path, "r") as f:
            data = yaml.safe_load(f)

        mapping = {}
        for old_id, new_id in data.get("mapping", {}).items():
            mapping[int(old_id)] = int(new_id)

        return mapping

    def convert(
        self,
        input_path: Union[str, Path],
        output_path: Union[str, Path],
        src_format: Optional[str] = None,
        dst_format: str = "coco",
        cat_map_path: Optional[Union[str, Path]] = None,
        categories: Optional[List[Dict[str, Any]]] = None,
        filters: Optional[List[Callable]] = None,
        transforms: Optional[List[Callable]] = None,
        num_workers: int = 1,
        use_threads: bool = False,
        progress_callback: Optional[Callable[[Dict[str, Any]], None]] = None,
        checkpoint_dir: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Convert annotations from src_format to dst_format.

        Args:
            input_path: path to the input data
            output_path: path to the output directory
            src_format: source format (auto-detected if None)
            dst_format: destination format (default: coco)
            cat_map_path: optional path to category mapping YAML file
            categories: optional list of category dictionaries
            filters: optional list of filter functions
            transforms: optional list of transform functions
            num_workers: number of parallel workers (1 = sequential)
            use_threads: use threads instead of processes
            progress_callback: optional callback for progress updates
            checkpoint_dir: optional directory for checkpoint files

        Returns:
            dictionary with conversion statistics
        """
        input_path = Path(input_path)
        output_path = Path(output_path)

        if src_format is None:
            src_format = self._detect_format(input_path)

        src_format = src_format.lower()
        dst_format = dst_format.lower()

        if src_format not in self._format_readers:
            raise ValueError(
                f"Unsupported source format: {src_format}. "
                f"Supported: {list(self._format_readers.keys())}"
            )

        if dst_format not in self._format_writers:
            raise ValueError(
                f"Unsupported destination format: {dst_format}. "
                f"Supported: {list(self._format_writers.keys())}"
            )

        ReaderClass = self._format_readers[src_format]
        WriterClass = self._format_writers[dst_format]

        reader = ReaderClass(str(input_path))
        writer = self._create_writer(
            WriterClass,
            str(output_path),
            dst_format,
            categories,
        )

        cat_map = self._load_cat_map(cat_map_path)

        final_transforms = transforms or []
        if cat_map:
            from ouroboros.core.pipeline import map_category_id
            final_transforms.append(map_category_id(cat_map))

        pipeline = Pipeline(
            num_workers=num_workers,
            use_threads=use_threads,
        )
        pipeline.read(reader)

        if filters:
            for f in filters:
                pipeline.filter(f)

        for t in final_transforms:
            pipeline.map(t)

        pipeline.write(writer)

        if checkpoint_dir:
            from ouroboros.core.checkpoint import CheckpointablePipeline
            checkpoint_pipeline = CheckpointablePipeline(
                base_pipeline=pipeline,
                checkpoint_dir=checkpoint_dir,
            )
            stats = checkpoint_pipeline.execute(reader, writer)
        else:
            stats = pipeline.execute()

        if progress_callback:
            progress_callback({
                'total': stats.get('processed', 0),
                'processed': stats.get('processed', 0),
                'errors': stats.get('errors', 0),
                'rate': stats.get('rate', 0.0),
            })

        return stats

    def _create_writer(
        self,
        writer_class: type,
        output_path: str,
        dst_format: str,
        categories: Optional[List[Dict[str, Any]]],
    ):
        """Create a writer instance with appropriate parameters.

        Args:
            writer_class: the writer class
            output_path: output path
            dst_format: destination format name
            categories: list of category dictionaries

        Returns:
            writer instance
        """
        if dst_format == "coco":
            return writer_class(output_path, categories=categories or [])
        elif dst_format == "yolo":
            class_names = [
                c.get("name", c.get("supercategory", f"class_{i}"))
                for i, c in enumerate(categories or [])
            ]
            return writer_class(output_path, classes=class_names)
        elif dst_format == "alpaca":
            return writer_class(output_path, output_file="alpaca_data.json")
        elif dst_format == "sharegpt":
            return writer_class(output_path, output_file="conversations.jsonl")
        elif dst_format == "parquet":
            return writer_class(output_path)
        elif dst_format == "cvat" or dst_format == "voc":
            label_names = [
                c.get("name", c.get("supercategory", f"class_{i}"))
                for i, c in enumerate(categories or [])
            ]
            return writer_class(output_path, labels=label_names)
        else:
            return writer_class(output_path)

    def get_supported_formats(self) -> Dict[str, Dict[str, bool]]:
        """Get all supported formats with reader/writer availability.

        Returns:
            dictionary mapping format names to their capabilities
        """
        return {
            fmt: {
                "reader": fmt in self._format_readers,
                "writer": fmt in self._format_writers,
            }
            for fmt in self.SUPPORTED_FORMATS
        }

    def merge(
        self,
        datasets: List[Dict[str, Any]],
        output_path: Union[str, Path],
        output_format: str = "coco",
        category_id_map: Optional[Dict[int, int]] = None,
    ) -> Dict[str, Any]:
        """Merge multiple datasets into one.

        Args:
            datasets: list of dataset specifications
                Each dict should contain:
                - path: path to the dataset
                - format: format name (coco, yolo, etc.)
                - categories: optional list of category IDs to filter
            output_path: path to the output directory
            output_format: output format (default: coco)
            category_id_map: optional global category ID remapping

        Returns:
            dictionary with merge statistics
        """
        output_path = Path(output_path)
        output_path.mkdir(parents=True, exist_ok=True)

        merger = DatasetMerger(str(output_path))

        for dataset in datasets:
            dataset_path = Path(dataset["path"])
            dataset_format = dataset.get("format")
            category_filter = dataset.get("categories")

            if dataset_format is None:
                dataset_format = self._detect_format(dataset_path)

            reader_class = self._format_readers.get(dataset_format.lower())
            if reader_class is None:
                raise ValueError(f"Unsupported format for merge: {dataset_format}")

            reader = reader_class(str(dataset_path))
            merger.add_source(
                reader=reader,
                category_filter=category_filter,
                metadata={"format": dataset_format, "path": str(dataset_path)},
            )

        return merger.merge(output_format=output_format, category_id_map=category_id_map)

    def merge_coco(
        self,
        datasets: List[Dict[str, Any]],
        output_path: Union[str, Path],
        output_annotations: str = "annotations.json",
    ) -> Dict[str, Any]:
        """Merge multiple COCO datasets with image copying.

        Args:
            datasets: list of dataset specifications
                Each dict should contain:
                - annotations: path to COCO annotations JSON
                - images: path to images directory
                - categories: optional list of category IDs to filter
                - output_categories: optional list of target category IDs
            output_path: path to the output directory
            output_annotations: name of the output annotations file

        Returns:
            dictionary with merge statistics
        """
        output_path = Path(output_path)
        output_path.mkdir(parents=True, exist_ok=True)

        merger = COCOMerger(str(output_path))

        for dataset in datasets:
            merger.add_dataset(
                annotations_path=dataset["annotations"],
                images_dir=dataset["images"],
                category_ids=dataset.get("categories"),
                output_category_ids=dataset.get("output_categories"),
            )

        output_file = merger.save(output_annotations)

        return {
            "merged": True,
            "images": len(merger._merged["images"]),
            "annotations": len(merger._merged["annotations"]),
            "categories": len(merger._merged["categories"]),
            "output_file": output_file,
        }

    def filter_dataset(
        self,
        input_path: Union[str, Path],
        output_path: Union[str, Path],
        src_format: Optional[str] = None,
        filters: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Filter a dataset based on criteria.

        Args:
            input_path: path to the input dataset
            output_path: path to the output directory
            src_format: source format (auto-detected if None)
            filters: dictionary of filter criteria
                - min_area: minimum annotation area
                - max_area: maximum annotation area
                - labels: list of allowed labels
                - image_ids: list of allowed image IDs

        Returns:
            dictionary with filtering statistics
        """
        from ouroboros.core.pipeline import Filter, filter_by_area, filter_by_label

        input_path = Path(input_path)
        output_path = Path(output_path)

        if src_format is None:
            src_format = self._detect_format(input_path)

        reader_class = self._format_readers.get(src_format.lower())
        writer_class = self._format_writers.get(src_format.lower())

        if reader_class is None or writer_class is None:
            raise ValueError(f"Unsupported format: {src_format}")

        reader = reader_class(str(input_path))

        categories = None
        if src_format == "coco":
            import json
            coco_path = input_path
            if input_path.is_dir():
                coco_path = input_path / "_annotations.coco.json"
            with open(coco_path, "r", encoding="utf-8") as f:
                coco_data = json.load(f)
                categories = coco_data.get("categories", [])

        writer = self._create_writer(writer_class, str(output_path), src_format, categories)

        pipeline = Pipeline()
        pipeline.read(reader)

        if filters:
            if "min_area" in filters or "max_area" in filters:
                pipeline.filter(filter_by_area(filters.get("min_area", 0)))

            if "labels" in filters:
                pipeline.filter(filter_by_label(filters["labels"]))

        pipeline.write(writer)
        stats = pipeline.execute()

        return stats


convert = OuroborosEngine().convert
