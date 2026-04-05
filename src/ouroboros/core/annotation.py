"""
Annotation data structures for Ouroboros.

Provides internal data structures for representing annotations
with support for various shape types and attributes.
"""

from typing import Dict, Any, List, Optional, Sequence, Iterator
from dataclasses import dataclass
from enum import Enum


class ShapeType(str, Enum):
    """Supported shape types for annotations."""
    RECTANGLE = "rectangle"
    POLYGON = "polygon"
    POLYLINE = "polyline"
    POINTS = "points"
    ELLIPSE = "ellipse"
    CUBOID = "cuboid"
    MASK = "mask"
    SKIP = "skip"


@dataclass
class Attribute:
    """An attribute associated with an annotation.

    Attributes are key-value pairs that provide additional information
    about an annotation, such as occluded, difficult, etc.
    """
    name: str
    value: Any


@dataclass
class AnnotationShape:
    """A shape annotation with label, geometry, and attributes.

    Represents a single annotation shape (box, polygon, etc.)
    attached to a specific frame.
    """
    type: str
    frame: int
    label: int
    points: Sequence[float]
    occluded: bool
    attributes: Sequence[Attribute]
    source: Optional[str] = None
    rotation: float = 0
    group: int = 0
    z_order: int = 0
    elements: Sequence["AnnotationShape"] = ()
    outside: bool = False
    id: Optional[int] = None
    score: float = 1.0


@dataclass
class Track:
    """A track representing a single object across multiple frames.

    Tracks maintain the identity of an object as it moves through
    a video or image sequence.
    """
    label: int
    group: int
    source: str
    shapes: Sequence[AnnotationShape]
    elements: Sequence[int] = ()
    id: Optional[int] = None


@dataclass
class Tag:
    """A frame-level tag annotation.

    Tags are label annotations that apply to an entire frame
    rather than to specific shapes.
    """
    frame: int
    label: int
    attributes: Sequence[Attribute]
    source: Optional[str] = None
    group: Optional[int] = None
    id: Optional[int] = None


@dataclass
class Frame:
    """A frame in a video or image sequence.

    Contains all annotations (shapes, tags) for a single frame.
    """
    idx: int
    id: int
    frame: int
    name: str
    width: int
    height: int
    shapes: Sequence[AnnotationShape] = None
    tags: Sequence[Tag] = None
    elements: Sequence[Any] = None
    labels: Dict[int, Dict[str, Any]] = None
    subset: Optional[str] = None
    task_id: Optional[int] = None


class LabelRegistry:
    """Registry for mapping between label names and IDs.

    Provides conversion between human-readable label names and
    internal integer IDs, along with attribute management.
    """

    def __init__(
        self,
        labels: Optional[List[Dict[str, Any]]] = None,
        soft_import: bool = False,
    ):
        """Initialize the label registry.

        Args:
            labels: list of label dictionaries with id, name, type, attributes
            soft_import: whether to create attributes during import
        """
        self._soft_import = soft_import
        self._label_map: Dict[int, Dict[str, Any]] = {}
        self._name_to_id: Dict[str, int] = {}
        self._attr_map: Dict[int, Dict[str, Dict[str, Any]]] = {}

        if labels:
            self._register_labels(labels)

    def _register_labels(self, labels: List[Dict[str, Any]]) -> None:
        """Register labels from label list.

        Args:
            labels: list of label dictionaries
        """
        for label in labels:
            label_id = label['id']
            label_name = label['name']

            self._label_map[label_id] = label
            self._name_to_id[label_name] = label_id

            self._attr_map[label_id] = {
                'mutable': {},
                'immutable': {},
                'spec': {}
            }

            for attr in label.get('attributes', []):
                attr_name = attr['name']
                attr_id = attr['id']
                mutable = attr.get('mutable', False)

                mapping_type = 'mutable' if mutable else 'immutable'
                self._attr_map[label_id][mapping_type][attr_id] = attr_name
                self._attr_map[label_id]['spec'][attr_id] = attr

    def get_id(self, name: str, parent_id: Optional[int] = None) -> int:
        """Get label ID by name.

        Args:
            name: label name
            parent_id: optional parent label ID for sublabels

        Returns:
            label ID

        Raises:
            ValueError: if label not found
        """
        if name not in self._name_to_id:
            raise ValueError("Label {!r} not found in registry".format(name))
        return self._name_to_id[name]

    def get_name(self, label_id: int) -> str:
        """Get label name by ID.

        Args:
            label_id: label ID

        Returns:
            label name
        """
        return self._label_map[label_id]['name']

    def get_attribute_name(self, attribute_id: int) -> Optional[str]:
        """Get attribute name by ID.

        Args:
            attribute_id: attribute ID

        Returns:
            attribute name or None
        """
        for attr_mapping in self._attr_map.values():
            if attribute_id in attr_mapping:
                return attr_mapping[attribute_id]
        return None

    def get_attribute_id(
        self,
        label_id: int,
        attr_name: str,
        attr_type: Optional[str] = None
    ) -> Optional[int]:
        """Get attribute ID by name.

        Args:
            label_id: label ID
            attr_name: attribute name
            attr_type: 'mutable', 'immutable', or None for both

        Returns:
            attribute ID or None
        """
        if label_id not in self._attr_map:
            return None

        attr_mapping = self._attr_map[label_id]

        if attr_type:
            for attr_id, name in attr_mapping.get(attr_type, {}).items():
                if name == attr_name:
                    return attr_id
        else:
            merged = {**attr_mapping.get('mutable', {}), **attr_mapping.get('immutable', {})}
            for attr_id, name in merged.items():
                if name == attr_name:
                    return attr_id

        return None

    def parse_attribute(
        self,
        label_id: int,
        attribute: Attribute,
        mutable: bool = False
    ) -> Dict[str, Any]:
        """Parse and validate an attribute.

        Args:
            label_id: label ID
            attribute: attribute to parse
            mutable: whether attribute is mutable

        Returns:
            dict with spec_id and value
        """
        spec_id = self.get_attribute_id(label_id, attribute.name)
        value = attribute.value

        if spec_id:
            spec = self._attr_map[label_id]['spec'][spec_id]
            input_type = spec.get('input_type', 'text')

            if input_type == 'number':
                pass
            elif input_type == 'checkbox':
                if isinstance(value, str):
                    value = value.lower() == 'true'
                elif isinstance(value, (bool, int, float)):
                    value = bool(value)

        elif self._soft_import:
            if isinstance(value, (int, float)):
                input_type = 'number'
            elif isinstance(value, bool):
                input_type = 'checkbox'
                value = str(value).lower()
            else:
                input_type = 'text'
                value = str(value)

            spec_id = None

        return {'spec_id': spec_id, 'value': value}

    def serialize_attributes(self, attributes: List[Dict[str, Any]]) -> List[Attribute]:
        """Serialize attributes to Attribute list.

        Args:
            attributes: list of attribute dicts with spec_id and value

        Returns:
            list of Attribute objects
        """
        exported = []
        for attr in attributes:
            attr_name = self.get_attribute_name(attr['spec_id'])
            if attr_name:
                exported.append(Attribute(
                    name=attr_name,
                    value=attr['value'],
                ))
        return exported

    @property
    def label_types(self) -> Dict[int, str]:
        """Get mapping of label IDs to label types."""
        return {
            label_id: label_data.get('type', 'rectangle')
            for label_id, label_data in self._label_map.items()
        }


class AnnotationIR:
    """Intermediate representation for annotations.

    A container that holds annotation data in an intermediate format
    that can be converted to various export formats.
    """

    def __init__(
        self,
        shapes: Optional[List[AnnotationShape]] = None,
        tracks: Optional[List[Track]] = None,
        tags: Optional[List[Tag]] = None,
        dimension: str = "2d",
    ):
        """Initialize annotation IR.

        Args:
            shapes: list of labeled shapes
            tracks: list of tracks
            tags: list of tags
            dimension: '2d' or '3d'
        """
        self.shapes = shapes or []
        self.tracks = tracks or []
        self.tags = tags or []
        self.dimension = dimension
        self._is_stream = False

    def __len__(self) -> int:
        return len(self.shapes)

    def add_shape(self, shape: AnnotationShape) -> None:
        """Add a labeled shape.

        Args:
            shape: shape to add
        """
        self.shapes.append(shape)

    def add_track(self, track: Track) -> None:
        """Add a track.

        Args:
            track: track to add
        """
        self.tracks.append(track)

    def add_tag(self, tag: Tag) -> None:
        """Add a tag.

        Args:
            tag: tag to add
        """
        self.tags.append(tag)


class FrameCollection:
    """Collection of frames with annotations.

    Provides access to frame data and annotations in a structured way.
    """

    def __init__(
        self,
        annotation_ir: AnnotationIR,
        label_registry: LabelRegistry,
        frame_info: Optional[Dict[int, Dict[str, Any]]] = None,
    ):
        """Initialize frame collection.

        Args:
            annotation_ir: annotation data
            label_registry: label registry
            frame_info: optional frame metadata
        """
        self._annotation_ir = annotation_ir
        self._label_registry = label_registry
        self._frame_info = frame_info or {}
        self._frame_map: Dict[int, Frame] = {}

    def __len__(self) -> int:
        return len(self._frame_info)

    def __iter__(self) -> Iterator[Frame]:
        """Iterate over frames."""
        for frame_data in self._frame_info.values():
            yield self._build_frame(frame_data)

    def get_frame(self, frame_idx: int) -> Optional[Frame]:
        """Get frame by index.

        Args:
            frame_idx: frame index

        Returns:
            Frame or None
        """
        if frame_idx in self._frame_info:
            return self._build_frame(self._frame_info[frame_idx])
        return None

    def _build_frame(self, info: Dict[str, Any]) -> Frame:
        """Build frame from info dict."""
        return Frame(
            idx=info.get('idx', 0),
            id=info.get('id', 0),
            frame=info.get('frame', 0),
            name=info.get('name', ''),
            width=info.get('width', 0),
            height=info.get('height', 0),
        )

    def get_frames_by_label(self, label_id: int) -> List[Frame]:
        """Get all frames containing shapes with the given label.

        Args:
            label_id: label ID

        Returns:
            list of Frame objects
        """
        result = []
        for frame in self:
            for shape in (frame.shapes or []):
                if shape.label == label_id:
                    result.append(frame)
                    break
        return result


def convert_to_records(
    annotation_data: Dict[str, Any],
    label_mapping: Dict[int, str],
) -> Iterator[Dict[str, Any]]:
    """Convert annotation data to Ouroboros record format.

    Args:
        annotation_data: annotation data dictionary
        label_mapping: mapping from label IDs to label names

    Yields:
        record dictionaries
    """
    for image_data in annotation_data.get('images', []):
        record = {
            'id': image_data.get('id'),
            'file_name': image_data.get('name'),
            'width': image_data.get('width', 0),
            'height': image_data.get('height', 0),
            'annotations': [],
        }

        from ouroboros.core.labels import Detection, Polyline

        for box in image_data.get('boxes', []):
            xtl = float(box.get('xtl', 0))
            ytl = float(box.get('ytl', 0))
            xbr = float(box.get('xbr', 0))
            ybr = float(box.get('ybr', 0))

            detection = Detection(
                label=label_mapping.get(box.get('label'), 'unknown'),
                bounding_box=[xtl, ytl, xbr - xtl, ybr - ytl],
                attributes=box.get('attributes', {}),
            )
            record['annotations'].append(detection)

        for polygon in image_data.get('polygons', []):
            points_str = polygon.get('points', '')
            points = []
            if points_str:
                for point in points_str.split(';'):
                    x, y = point.split(',')
                    points.append([float(x), float(y)])

            polyline = Polyline(
                label=label_mapping.get(polygon.get('label'), 'unknown'),
                points=[points],
                closed=True,
                filled=True,
            )
            record['annotations'].append(polyline)

        yield record
