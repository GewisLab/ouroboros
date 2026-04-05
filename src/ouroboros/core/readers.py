"""
Dataset readers for Ouroboros.

Provides streaming interfaces for importing datasets from various sources.
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, List, Iterator, Optional, Callable
from pathlib import Path
import random
import itertools


class BaseReader(ABC):
    """Base interface for reading datasets.

    Readers provide a streaming interface for accessing samples from
    a dataset directory or data source.

    Args:
        dataset_dir (None): the dataset directory. May be optional for some readers
        shuffle (False): whether to randomly shuffle the sample order
        seed (None): a random seed to use when shuffling
        max_samples (None): maximum number of samples to read. By default,
            all samples are read
    """

    def __init__(
        self,
        dataset_dir: Optional[str] = None,
        shuffle: bool = False,
        seed: Optional[int] = None,
        max_samples: Optional[int] = None,
    ):
        if dataset_dir is not None:
            dataset_dir = Path(dataset_dir)

        self.dataset_dir = dataset_dir
        self.shuffle = shuffle
        self.seed = seed
        self.max_samples = max_samples
        self._iter = None

    def __enter__(self):
        self.setup()
        return self

    def __exit__(self, *args):
        self.close(*args)

    def __iter__(self):
        return self

    def __len__(self) -> int:
        """Total number of samples to be read.

        Raises:
            TypeError: if the total is not known in advance
        """
        raise TypeError(
            "The number of samples in %s is not known a priori"
            % type(self).__name__
        )

    def __next__(self) -> Dict[str, Any]:
        """Get the next sample.

        Returns:
            sample dictionary

        Raises:
            StopIteration: when no more samples available
        """
        raise NotImplementedError("subclass must implement __next__()")

    @property
    def has_metadata(self) -> bool:
        """Whether this reader provides dataset metadata."""
        return False

    def setup(self) -> None:
        """Initialize reader before first sample is read.

        Called automatically when entering context manager.
        """
        pass

    def get_metadata(self) -> Dict[str, Any]:
        """Get dataset metadata.

        Returns:
            metadata dictionary
        """
        if not self.has_metadata:
            raise ValueError(
                "%s does not provide metadata" % type(self).__name__
            )
        raise NotImplementedError("subclass must implement get_metadata()")

    def close(self, *args) -> None:
        """Cleanup after reading is complete.

        Called automatically when exiting context manager.
        """
        pass

    def _preprocess(self, items: List) -> List:
        """Apply shuffle, seed, and max_samples to item list.

        Args:
            items: list of items to process

        Returns:
            processed list
        """
        if self.shuffle:
            _random = random.Random(self.seed)
            items = list(items).copy()
            _random.shuffle(items)

        if self.max_samples is not None:
            if isinstance(items, (list, tuple)):
                items = items[: self.max_samples]
            else:
                items = list(itertools.islice(items, self.max_samples))

        return items


class StreamReader(BaseReader):
    """Base class for streaming readers.

    Streaming readers yield samples one at a time without loading
    the entire dataset into memory.
    """

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def read_stream(self) -> Iterator[Dict[str, Any]]:
        """Yield samples as a stream.

        Yields:
            sample dictionaries
        """
        for item in self:
            yield item


class BatchReader(BaseReader):
    """Base class for batch readers.

    Batch readers import entire sample collections at once for
    formats that require aggregate processing.

    Args:
        dataset_dir (None): the dataset directory
        shuffle (False): whether to shuffle
        seed (None): random seed
        max_samples (None): maximum samples
    """

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def __next__(self):
        raise ValueError(
            "Use read_batch() for %s instances"
            % type(self).__name__
        )

    @abstractmethod
    def read_batch(
        self,
        sample_collection: Any = None,
        tags: Optional[List[str]] = None,
        progress: Optional[Callable] = None,
    ) -> List[str]:
        """Read entire sample collection as a batch.

        Args:
            sample_collection: optional sample collection
            tags (None): tags to attach to samples
            progress (None): progress callback

        Returns:
            list of sample IDs
        """
        raise NotImplementedError("subclass must implement read_batch()")


class UnlabeledReader(StreamReader):
    """Base for reading unlabeled image datasets.

    Args:
        dataset_dir (None): the dataset directory
        shuffle (False): whether to shuffle
        seed (None): random seed
        max_samples (None): maximum samples
    """

    @property
    def needs_metadata(self) -> bool:
        """Whether this reader requires image metadata."""
        raise NotImplementedError(
            "subclass must implement needs_metadata"
        )

    @abstractmethod
    def read_sample(self, image_or_path: Any, metadata: Optional[Any] = None) -> str:
        """Read a single sample.

        Args:
            image_or_path: image data or path
            metadata (None): image metadata

        Returns:
            sample ID
        """
        raise NotImplementedError("subclass must implement read_sample()")


class LabeledReader(StreamReader):
    """Base for reading labeled image datasets.

    Args:
        dataset_dir (None): the dataset directory
        shuffle (False): whether to shuffle
        seed (None): random seed
        max_samples (None): maximum samples
    """

    @property
    def label_type(self):
        """The label type produced by this reader."""
        raise NotImplementedError("subclass must implement label_type")

    @property
    def needs_metadata(self) -> bool:
        """Whether this reader requires image metadata."""
        raise NotImplementedError(
            "subclass must implement needs_metadata"
        )

    @abstractmethod
    def read_sample(
        self,
        image_or_path: Any,
        label: Any,
        metadata: Optional[Any] = None,
    ) -> str:
        """Read a single labeled sample.

        Args:
            image_or_path: image data or path
            label: label data
            metadata (None): image metadata

        Returns:
            sample ID
        """
        raise NotImplementedError("subclass must implement read_sample()")


class ClassificationReader(LabeledReader):
    """Reader for image classification datasets.

    Produces samples with a single Classification label.
    """

    @property
    def label_type(self):
        from ouroboros.core.labels import Classification
        return Classification

    def __next__(self) -> Dict[str, Any]:
        """Get next classification sample.

        Returns:
            dict with image_or_path, label, and optional metadata
        """
        raise NotImplementedError("subclass must implement __next__()")


class DetectionReader(LabeledReader):
    """Reader for object detection datasets.

    Produces samples with Detections labels.
    """

    @property
    def label_type(self):
        from ouroboros.core.labels import Detections
        return Detections

    def __next__(self) -> Dict[str, Any]:
        """Get next detection sample.

        Returns:
            dict with image_or_path, label, and optional metadata
        """
        raise NotImplementedError("subclass must implement __next__()")


class COCOReader(StreamReader):
    """Reader for COCO format datasets.

    Supports COCO detection and classification formats.
    """

    @property
    def has_metadata(self) -> bool:
        return True

    def __init__(
        self,
        dataset_dir: str,
        images_path: Optional[str] = None,
        annotations_path: Optional[str] = None,
        include_other: bool = False,
        **kwargs
    ):
        super().__init__(dataset_dir=dataset_dir, **kwargs)
        self.images_path = images_path
        self.annotations_path = annotations_path
        self.include_other = include_other

    def setup(self) -> None:
        """Initialize by loading COCO annotations."""
        import json

        if self.annotations_path is None:
            ann_path = Path(self.dataset_dir) / "_annotations.coco.json"
            if ann_path.exists():
                self.annotations_path = ann_path
            else:
                json_files = list(Path(self.dataset_dir).glob("*.json"))
                for f in json_files:
                    if "coco" in f.name.lower() or "annotation" in f.name.lower():
                        self.annotations_path = f
                        break

        if self.images_path is None:
            self.images_path = str(self.dataset_dir)

        with open(self.annotations_path, 'r') as f:
            self._data = json.load(f)

        self._image_ids = [img['id'] for img in self._data.get('images', [])]
        self._image_ids = self._preprocess(self._image_ids)
        self._iter = iter(self._image_ids)

    def __len__(self) -> int:
        return len(self._image_ids)

    def __next__(self) -> Dict[str, Any]:
        image_id = next(self._iter)
        image_info = next(
            (img for img in self._data['images'] if img['id'] == image_id),
            None
        )

        if image_info is None:
            raise StopIteration

        annotations = [
            ann for ann in self._data.get('annotations', [])
            if ann['image_id'] == image_id
        ]

        from ouroboros.core.labels import Detection, Detections

        detections = []
        for ann in annotations:
            det = Detection(
                id=ann.get('id'),
                label=self._get_category_name(ann['category_id']),
                category_id=ann['category_id'],
                bounding_box=ann.get('bbox'),
                area=ann.get('area'),
                is_crowd=bool(ann.get('iscrowd', 0)),
                confidence=ann.get('score'),
            )
            detections.append(det)

        return {
            'id': image_id,
            'file_name': image_info.get('file_name'),
            'width': image_info.get('width'),
            'height': image_info.get('height'),
            'annotations': Detections(detections=detections) if detections else None,
        }

    def _get_category_name(self, category_id: int) -> str:
        for cat in self._data.get('categories', []):
            if cat['id'] == category_id:
                return cat.get('name', 'unknown')
        return 'unknown'

    def get_metadata(self) -> Dict[str, Any]:
        return {
            'num_images': len(self._data.get('images', [])),
            'num_annotations': len(self._data.get('annotations', [])),
            'num_categories': len(self._data.get('categories', [])),
            'categories': self._data.get('categories', []),
        }


class YOLOReader(StreamReader):
    """Reader for YOLO format datasets.

    Supports YOLO detection format with train/val splits.
    """

    @property
    def label_type(self):
        from ouroboros.core.labels import Detections
        return Detections

    @property
    def needs_metadata(self) -> bool:
        return False

    def setup(self) -> None:
        """Initialize by finding image and label files."""
        self.dataset_path = Path(self.dataset_dir)

        train_file = self.dataset_path / "train.txt"
        val_file = self.dataset_path / "val.txt"

        if train_file.exists():
            self._image_list = self._read_image_list(train_file)
        elif val_file.exists():
            self._image_list = self._read_image_list(val_file)
        else:
            self._image_list = self._find_all_images()

        self._image_list = self._preprocess(self._image_list)
        self._iter = iter(self._image_list)

    def _read_image_list(self, path: Path) -> List[Path]:
        with open(path, 'r') as f:
            return [Path(line.strip()) for line in f if line.strip()]

    def _find_all_images(self) -> List[Path]:
        extensions = {'.jpg', '.jpeg', '.png', '.bmp', '.tif', '.tiff'}
        images = []
        for ext in extensions:
            images.extend(self.dataset_path.glob(f"**/*{ext}"))
        return sorted(images)

    def __len__(self) -> int:
        return len(self._image_list)

    def __next__(self) -> Dict[str, Any]:
        image_path = next(self._iter)
        label_path = self._get_label_path(image_path)

        from ouroboros.core.labels import Detection, Detections

        detections = []
        if label_path and label_path.exists():
            with open(label_path, 'r') as f:
                for line in f:
                    parts = line.strip().split()
                    if len(parts) >= 5:
                        class_id = int(parts[0])
                        bbox = [float(x) for x in parts[1:5]]
                        detections.append(Detection(
                            label=self._get_class_name(class_id),
                            category_id=class_id,
                            bounding_box=bbox,
                        ))

        return {
            'id': image_path.stem,
            'file_name': str(image_path),
            'width': 0,
            'height': 0,
            'annotations': Detections(detections=detections) if detections else None,
        }

    def _get_label_path(self, image_path: Path) -> Path:
        label_path = image_path.with_suffix('.txt')
        if label_path.exists():
            return label_path

        alt_path = self.dataset_path / "labels" / image_path.stem / (image_path.stem + '.txt')
        if alt_path.exists():
            return alt_path

        return None

    def _get_class_name(self, class_id: int) -> str:
        names_file = self.dataset_path / "obj.names"
        if not names_file.exists():
            return f"class_{class_id}"

        with open(names_file, 'r') as f:
            lines = [l.strip() for l in f.readlines()]

        if class_id < len(lines):
            return lines[class_id]
        return f"class_{class_id}"
