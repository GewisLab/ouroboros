"""
Dataset metadata system for Ouroboros.

Provides complete metadata tracking similar to DVC/MLflow:
- Dataset identity and versioning
- Data lineage tracking
- Processing history
- Quality metrics
"""

import hashlib
import json
import uuid
from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import Dict, Any, List, Optional, Set
from pathlib import Path


@dataclass
class ProcessingStep:
    """Record of a processing step in the pipeline."""
    step_name: str
    timestamp: str
    parameters: Dict[str, Any] = field(default_factory=dict)
    input_version: str = ""
    output_version: str = ""
    duration_seconds: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ProcessingStep':
        return cls(**data)


@dataclass
class DatasetMetadata:
    """Complete dataset metadata container.

    Attributes:
        name: Dataset name
        version: Semantic version (e.g., "1.0.0")
        dataset_id: Globally unique identifier
        source_uri: Original data source path/URL
        source_format: Original data format
        created_at: Creation timestamp
        created_by: Creator identifier
        num_records: Number of records
        num_images: Number of images (if applicable)
        num_annotations: Number of annotations (if applicable)
        size_bytes: Total size in bytes
        checksum: SHA256 checksum of the data
        quality_score: Quality score (0.0 - 1.0)
        validation_errors: List of validation errors
        tags: Custom tags for categorization
        domain: Data domain (cv, nlp, audio, etc.)
        task_type: Task type (detection, classification, etc.)
        processing_history: List of processing steps
        custom: Custom metadata dictionary
    """
    name: str
    version: str = "1.0.0"
    dataset_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    source_uri: str = ""
    source_format: str = ""
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    created_by: str = "ouroboros"
    num_records: int = 0
    num_images: Optional[int] = None
    num_annotations: Optional[int] = None
    size_bytes: int = 0
    checksum: str = ""
    quality_score: float = 1.0
    validation_errors: List[str] = field(default_factory=list)
    tags: List[str] = field(default_factory=list)
    domain: str = ""
    task_type: str = ""
    processing_history: List[ProcessingStep] = field(default_factory=list)
    custom: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        data['processing_history'] = [asdict(s) for s in self.processing_history]
        return data

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'DatasetMetadata':
        if 'processing_history' in data:
            data['processing_history'] = [
                ProcessingStep(**s) if isinstance(s, dict) else s
                for s in data['processing_history']
            ]
        return cls(**data)

    def add_processing_step(
        self,
        step_name: str,
        parameters: Optional[Dict[str, Any]] = None,
        duration_seconds: float = 0.0
    ) -> 'DatasetMetadata':
        """Add a processing step to the history."""
        step = ProcessingStep(
            step_name=step_name,
            timestamp=datetime.now().isoformat(),
            parameters=parameters or {},
            input_version=self.version,
            output_version=self.version,
            duration_seconds=duration_seconds,
        )
        self.processing_history.append(step)
        return self

    def compute_checksum(self, data_path: Path) -> str:
        """Compute SHA256 checksum of the dataset."""
        sha256 = hashlib.sha256()

        if data_path.is_file():
            with open(data_path, 'rb') as f:
                for chunk in iter(lambda: f.read(8192), b''):
                    sha256.update(chunk)
        elif data_path.is_dir():
            for file_path in sorted(data_path.rglob('*')):
                if file_path.is_file():
                    sha256.update(str(file_path.relative_to(data_path)).encode())
                    with open(file_path, 'rb') as f:
                        for chunk in iter(lambda: f.read(8192), b''):
                            sha256.update(chunk)

        self.checksum = sha256.hexdigest()
        return self.checksum


class MetadataStore:
    """Metadata storage with DVC/MLflow-style tracking.

    Provides methods to save, load, query, and manage dataset metadata.

    Usage:
        store = MetadataStore("./metadata")
        store.save(metadata)

        loaded = store.load(dataset_id)
        results = store.query({"domain": "cv", "task_type": "detection"})
    """

    def __init__(self, store_dir: str = ".ouroboros_metadata"):
        self.store_dir = Path(store_dir)
        self.store_dir.mkdir(parents=True, exist_ok=True)
        self._index_file = self.store_dir / "index.json"
        self._load_index()

    def _load_index(self) -> None:
        """Load or initialize the metadata index."""
        if self._index_file.exists():
            with open(self._index_file, 'r', encoding='utf-8') as f:
                self._index = json.load(f)
        else:
            self._index: Dict[str, Dict[str, Any]] = {}

    def _save_index(self) -> None:
        """Save the metadata index."""
        with open(self._index_file, 'w', encoding='utf-8') as f:
            json.dump(self._index, f, indent=2, ensure_ascii=False)

    def save(self, metadata: DatasetMetadata) -> str:
        """Save metadata and return the dataset_id.

        Args:
            metadata: DatasetMetadata to save

        Returns:
            The dataset_id
        """
        dataset_id = metadata.dataset_id

        metadata_file = self.store_dir / f"{dataset_id}.json"
        with open(metadata_file, 'w', encoding='utf-8') as f:
            json.dump(metadata.to_dict(), f, indent=2, ensure_ascii=False)

        self._index[dataset_id] = {
            'name': metadata.name,
            'version': metadata.version,
            'created_at': metadata.created_at,
            'tags': metadata.tags,
            'domain': metadata.domain,
            'task_type': metadata.task_type,
        }
        self._save_index()

        return dataset_id

    def load(self, dataset_id: str) -> Optional[DatasetMetadata]:
        """Load metadata by dataset_id.

        Args:
            dataset_id: The dataset identifier

        Returns:
            DatasetMetadata if found, None otherwise
        """
        metadata_file = self.store_dir / f"{dataset_id}.json"
        if not metadata_file.exists():
            return None

        with open(metadata_file, 'r', encoding='utf-8') as f:
            data = json.load(f)

        return DatasetMetadata.from_dict(data)

    def query(self, filters: Dict[str, Any]) -> List[DatasetMetadata]:
        """Query datasets by filters.

        Args:
            filters: Dictionary of field -> value filters.
                    Supports exact match and wildcard patterns.

        Returns:
            List of matching DatasetMetadata
        """
        results = []

        for dataset_id, index_data in self._index.items():
            match = True

            for key, value in filters.items():
                if key not in index_data:
                    match = False
                    break

                index_value = index_data[key]

                if isinstance(value, str) and '*' in value:
                    if not self._wildcard_match(index_value, value):
                        match = False
                        break
                elif index_value != value:
                    match = False
                    break

            if match:
                metadata = self.load(dataset_id)
                if metadata:
                    results.append(metadata)

        return results

    def _wildcard_match(self, text: str, pattern: str) -> bool:
        """Simple wildcard matching (supports * and ?)."""
        import fnmatch
        return fnmatch.fnmatch(text.lower(), pattern.lower())

    def list_datasets(self) -> List[Dict[str, Any]]:
        """List all datasets in the store.

        Returns:
            List of dataset index entries
        """
        return list(self._index.values())

    def delete(self, dataset_id: str) -> bool:
        """Delete a dataset's metadata.

        Args:
            dataset_id: The dataset identifier

        Returns:
            True if deleted, False if not found
        """
        if dataset_id not in self._index:
            return False

        metadata_file = self.store_dir / f"{dataset_id}.json"
        if metadata_file.exists():
            metadata_file.unlink()

        del self._index[dataset_id]
        self._save_index()

        return True


def log_dataset(
    dataset_path: Path,
    name: str,
    domain: str = "",
    task_type: str = "",
    tags: Optional[List[str]] = None,
    store_dir: str = ".ouroboros_metadata"
) -> DatasetMetadata:
    """Automatically scan a dataset and create metadata.

    Args:
        dataset_path: Path to the dataset
        name: Dataset name
        domain: Data domain (cv, nlp, audio)
        task_type: Task type (detection, classification, etc.)
        tags: Custom tags
        store_dir: Metadata store directory

    Returns:
        Created DatasetMetadata
    """
    metadata = DatasetMetadata(
        name=name,
        domain=domain,
        task_type=task_type,
        tags=tags or [],
        source_uri=str(dataset_path),
    )

    if dataset_path.is_file():
        metadata.size_bytes = dataset_path.stat().st_size
        metadata.source_format = dataset_path.suffix.lstrip('.')

    elif dataset_path.is_dir():
        total_size = 0
        file_count = 0

        for item in dataset_path.rglob('*'):
            if item.is_file():
                total_size += item.stat().st_size
                file_count += 1

                if item.suffix in ['.jpg', '.jpeg', '.png', '.gif', '.bmp']:
                    metadata.num_images = (metadata.num_images or 0) + 1

        metadata.size_bytes = total_size

        json_files = list(dataset_path.glob('*.json'))
        for json_file in json_files:
            try:
                with open(json_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    if isinstance(data, list):
                        metadata.num_records = len(data)
                    elif isinstance(data, dict):
                        if 'annotations' in data:
                            metadata.num_annotations = len(data['annotations'])
                        if 'images' in data:
                            metadata.num_images = len(data['images'])
            except:
                pass

    metadata.compute_checksum(dataset_path)

    store = MetadataStore(store_dir)
    store.save(metadata)

    return metadata
