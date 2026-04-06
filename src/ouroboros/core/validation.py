"""
Data validation pipeline for Ouroboros.

Provides multi-layer data validation including:
- Required fields validation
- Schema validation
- Cross-reference validation
- Business rule validation
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Dict, Any, List, Optional, Set, Callable, Iterator
from enum import Enum


@dataclass
class ValidationResult:
    """Validation result container."""
    is_valid: bool = True
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)

    def merge(self, other: 'ValidationResult') -> 'ValidationResult':
        """Merge two validation results."""
        return ValidationResult(
            is_valid=self.is_valid and other.is_valid,
            errors=self.errors + other.errors,
            warnings=self.warnings + other.warnings,
        )

    def add_error(self, message: str) -> 'ValidationResult':
        """Add an error."""
        self.errors.append(message)
        self.is_valid = False
        return self

    def add_warning(self, message: str) -> 'ValidationResult':
        """Add a warning."""
        self.warnings.append(message)
        return self


class Validator(ABC):
    """Abstract base class for validators."""

    @abstractmethod
    def validate(self, record: Dict[str, Any]) -> ValidationResult:
        """Validate a single record.

        Args:
            record: The record to validate

        Returns:
            ValidationResult with validation status
        """
        pass

    def __call__(self, record: Dict[str, Any]) -> ValidationResult:
        return self.validate(record)


class RequiredFieldsValidator(Validator):
    """Validates that required fields are present."""

    def __init__(self, fields: List[str]):
        self.fields = fields

    def validate(self, record: Dict[str, Any]) -> ValidationResult:
        result = ValidationResult()
        missing = [f for f in self.fields if f not in record or record[f] is None]
        if missing:
            result.add_error(f"Missing required fields: {missing}")
        return result


class FieldTypeValidator(Validator):
    """Validates field types."""

    def __init__(self, field_types: Dict[str, type]):
        self.field_types = field_types

    def validate(self, record: Dict[str, Any]) -> ValidationResult:
        result = ValidationResult()
        for field_name, expected_type in self.field_types.items():
            if field_name not in record:
                continue
            value = record[field_name]
            if value is not None and not isinstance(value, expected_type):
                result.add_error(
                    f"Field '{field_name}' expected type {expected_type.__name__}, "
                    f"got {type(value).__name__}"
                )
        return result


class RangeValidator(Validator):
    """Validates numeric fields are within range."""

    def __init__(
        self,
        field_ranges: Dict[str, tuple],
        allow_none: bool = True
    ):
        self.field_ranges = field_ranges
        self.allow_none = allow_none

    def validate(self, record: Dict[str, Any]) -> ValidationResult:
        result = ValidationResult()
        for field_name, (min_val, max_val) in self.field_ranges.items():
            if field_name not in record:
                continue
            value = record[field_name]
            if value is None and self.allow_none:
                continue
            if value is not None:
                if value < min_val or value > max_val:
                    result.add_error(
                        f"Field '{field_name}' value {value} outside range [{min_val}, {max_val}]"
                    )
        return result


class BBoxValidator(Validator):
    """Validates bounding box format and values.

    Supports COCO format: [x, y, width, height]
    Supports YOLO format: [x_center, y_center, width, height] (normalized)
    """

    def __init__(
        self,
        format: str = "coco",
        image_width: Optional[int] = None,
        image_height: Optional[int] = None,
        allow_partial: bool = True
    ):
        self.format = format.lower()
        self.image_width = image_width
        self.image_height = image_height
        self.allow_partial = allow_partial

    def validate(self, record: Dict[str, Any]) -> ValidationResult:
        result = ValidationResult()

        bboxes = record.get('bboxes', [])
        if not isinstance(bboxes, list):
            result.add_error("'bboxes' must be a list")
            return result

        for i, bbox in enumerate(bboxes):
            if not isinstance(bbox, (list, tuple)) or len(bbox) != 4:
                result.add_error(f"Bbox[{i}] must be [x, y, w, h] with 4 values")
                continue

            x, y, w, h = bbox

            if self.format == "coco":
                if w <= 0 or h <= 0:
                    result.add_error(f"Bbox[{i}] width/height must be positive, got [{x}, {y}, {w}, {h}]")
                if x < 0 or y < 0:
                    result.add_error(f"Bbox[{i}] x/y must be non-negative, got [{x}, {y}, {w}, {h}]")
                if self.image_width and x + w > self.image_width:
                    if not self.allow_partial:
                        result.add_warning(f"Bbox[{i}] extends beyond image width")
                if self.image_height and y + h > self.image_height:
                    if not self.allow_partial:
                        result.add_warning(f"Bbox[{i}] extends beyond image height")

            elif self.format == "yolo":
                if w <= 0 or h <= 0:
                    result.add_error(f"Bbox[{i}] width/height must be positive")
                if x < 0 or x > 1 or y < 0 or y > 1:
                    result.add_error(f"Bbox[{i}] normalized coords must be in [0, 1]")

        return result


class CategoryIdValidator(Validator):
    """Validates category IDs exist in known categories."""

    def __init__(self, valid_ids: Set[int]):
        self.valid_ids = valid_ids

    def validate(self, record: Dict[str, Any]) -> ValidationResult:
        result = ValidationResult()

        category_ids = record.get('category_ids', [])
        if not isinstance(category_ids, list):
            category_ids = [category_ids]

        for cat_id in category_ids:
            if cat_id is not None and cat_id not in self.valid_ids:
                result.add_error(f"Unknown category_id: {cat_id}")

        return result


class CrossReferenceValidator(Validator):
    """Validates cross-references between records.

    For example, validates that image_id in annotations exists in images list.
    """

    def __init__(self, known_ids: Set[int], id_field: str = "image_id"):
        self.known_ids = known_ids
        self.id_field = id_field

    def validate(self, record: Dict[str, Any]) -> ValidationResult:
        result = ValidationResult()

        ref_id = record.get(self.id_field)
        if ref_id is not None and ref_id not in self.known_ids:
            result.add_error(f"Orphan {self.id_field}: {ref_id} not in known IDs")

        return result


class TextFieldValidator(Validator):
    """Validates text fields are non-empty and within length bounds."""

    def __init__(
        self,
        min_length: int = 1,
        max_length: Optional[int] = None,
        required: bool = True
    ):
        self.min_length = min_length
        self.max_length = max_length
        self.required = required

    def validate(self, record: Dict[str, Any]) -> ValidationResult:
        result = ValidationResult()

        text = record.get('text') or record.get('instruction') or record.get('output', '')

        if not text:
            if self.required:
                result.add_error("Text field is empty")
            return result

        if len(text) < self.min_length:
            result.add_error(f"Text too short: {len(text)} < {self.min_length}")

        if self.max_length and len(text) > self.max_length:
            result.add_warning(f"Text too long: {len(text)} > {self.max_length}")

        return result


class DataValidationPipeline:
    """Pipeline that applies multiple validators to records.

    Usage:
        pipeline = DataValidationPipeline()
        pipeline.add(RequiredFieldsValidator(['image_id', 'bbox']))
        pipeline.add(BBoxValidator())
        pipeline.add(CategoryIdValidator({1, 2, 3}))

        for record in records:
            result = pipeline.validate(record)
            if not result.is_valid:
                handle_errors(result.errors)
    """

    def __init__(self):
        self.validators: List[Validator] = []
        self._error_count = 0
        self._warning_count = 0
        self._validated_count = 0

    def add(self, validator: Validator) -> 'DataValidationPipeline':
        """Add a validator to the pipeline."""
        self.validators.append(validator)
        return self

    def validate(self, record: Dict[str, Any]) -> ValidationResult:
        """Validate a record through all validators."""
        result = ValidationResult()

        for validator in self.validators:
            validator_result = validator.validate(record)
            result = result.merge(validator_result)

        self._validated_count += 1
        if not result.is_valid:
            self._error_count += 1
        self._warning_count += len(result.warnings)

        return result

    def validate_stream(
        self,
        records: Iterator[Dict[str, Any]]
    ) -> Iterator[tuple[Dict[str, Any], ValidationResult]]:
        """Validate records stream, yielding (record, result) pairs."""
        for record in records:
            result = self.validate(record)
            yield record, result

    def filter_valid(self, records: Iterator[Dict[str, Any]]) -> Iterator[Dict[str, Any]]:
        """Yield only valid records."""
        for record in records:
            result = self.validate(record)
            if result.is_valid:
                yield record

    def get_stats(self) -> Dict[str, int]:
        """Get validation statistics."""
        return {
            'validated': self._validated_count,
            'errors': self._error_count,
            'warnings': self._warning_count,
            'error_rate': self._error_count / max(1, self._validated_count),
        }

    def reset_stats(self) -> None:
        """Reset statistics counters."""
        self._error_count = 0
        self._warning_count = 0
        self._validated_count = 0


def create_coco_validation_pipeline(
    categories: Optional[List[Dict[str, Any]]] = None,
    image_ids: Optional[Set[int]] = None
) -> DataValidationPipeline:
    """Create a validation pipeline for COCO format.

    Args:
        categories: List of category dicts with 'id' field
        image_ids: Set of valid image IDs

    Returns:
        Configured DataValidationPipeline
    """
    pipeline = DataValidationPipeline()

    pipeline.add(RequiredFieldsValidator(['id', 'image_id', 'category_id']))

    if categories:
        valid_cat_ids = {c['id'] for c in categories}
        pipeline.add(CategoryIdValidator(valid_cat_ids))

    if image_ids:
        pipeline.add(CrossReferenceValidator(image_ids, 'image_id'))

    return pipeline


def create_sharegpt_validation_pipeline() -> DataValidationPipeline:
    """Create a validation pipeline for ShareGPT format."""
    pipeline = DataValidationPipeline()

    pipeline.add(RequiredFieldsValidator(['conversations']))
    pipeline.add(TextFieldValidator(min_length=1))

    def validate_conversation_structure(record: Dict) -> ValidationResult:
        result = ValidationResult()
        conversations = record.get('conversations', [])
        if not isinstance(conversations, list):
            result.add_error("'conversations' must be a list")
            return result
        for i, msg in enumerate(conversations):
            if not isinstance(msg, dict):
                result.add_error(f"Message[{i}] must be a dict")
                continue
            if 'role' not in msg:
                result.add_error(f"Message[{i}] missing 'role'")
            if 'content' not in msg:
                result.add_error(f"Message[{i}] missing 'content'")
        return result

    pipeline.add(ValidatorAdapter(validate_conversation_structure))

    return pipeline


class ValidatorAdapter(Validator):
    """Adapter to convert a function to a Validator."""

    def __init__(self, func: Callable[[Dict[str, Any]], ValidationResult]):
        self.func = func

    def validate(self, record: Dict[str, Any]) -> ValidationResult:
        return self.func(record)


class ValidationReport:
    """生成验证报告"""

    def __init__(self, pipeline: DataValidationPipeline):
        self.pipeline = pipeline

    def generate(self) -> str:
        stats = self.pipeline.get_stats()

        report = []
        report.append("=" * 50)
        report.append("Data Validation Report")
        report.append("=" * 50)
        report.append(f"Total Validated: {stats['validated']}")
        report.append(f"Errors: {stats['errors']} ({100*stats['error_rate']:.2f}%)")
        report.append(f"Warnings: {stats['warnings']}")
        report.append("=" * 50)

        return "\n".join(report)
