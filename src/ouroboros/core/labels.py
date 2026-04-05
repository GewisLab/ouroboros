"""
Unified Intermediate Representation (UIR) for Ouroboros.

This module provides the core data models for representing annotations
across different formats (CV, NLP, LLM/SFT).
"""

from typing import Optional, List, Dict, Any, Union, Callable, ClassVar
from pydantic import BaseModel, Field
from enum import Enum


class LabelType(str, Enum):
    """Enumeration of supported label types."""
    CLASSIFICATION = "classification"
    DETECTION = "detection"
    SEGMENTATION = "segmentation"
    KEYPOINT = "keypoint"
    POLYLINE = "polyline"
    REGRESSION = "regression"
    TEMPORAL = "temporal"
    GEO = "geo"
    AUDIO = "audio"
    VIDEO = "video"
    TEXT = "text"
    TRANSLATION = "translation"
    TRANSLATION_VARIABLE = "translation_variable"


class Modality(str, Enum):
    """Enumeration of data modalities."""
    CV = "cv"
    NLP = "nlp"
    LLM = "llm"
    AUDIO = "audio"
    VIDEO = "video"
    MULTI = "multi"


class Attribute(BaseModel):
    """Base class for attributes.

    Attribute instances represent an atomic piece of information, its
    ``value``, usually embedded with a ``name`` within another Label instance.
    """
    name: str
    value: Any
    confidence: Optional[float] = None


class Classification(BaseModel):
    """A classification label.

    Args:
        label (None): the label string
        confidence (None): a confidence in ``[0, 1]`` for the classification
        logits (None): prediction logits
    """
    label: str
    confidence: Optional[float] = None
    logits: Optional[List[float]] = None

    def to_shapely(self) -> Any:
        """Convert to shapely Point for classification.

        Returns:
            shapely Point or None
        """
        return None

    def to_polyline(self, **kwargs) -> "Polyline":
        """Convert to Polyline representation."""
        return Polyline(label=self.label, **kwargs)

    def to_detection(self, **kwargs) -> "Detection":
        """Convert to Detection representation."""
        return Detection(label=self.label, confidence=self.confidence, **kwargs)


class Classifications(BaseModel):
    """A list of classifications for an image.

    Args:
        classifications (None): a list of :class:`Classification` instances
    """
    classifications: List[Classification] = Field(default_factory=list)

    def to_shapely(self) -> Any:
        """Convert to shapely MultiPoint."""
        return None

    def to_detections(self) -> "Detections":
        """Convert to Detections."""
        return Detections(detections=[c.to_detection() for c in self.classifications])


class BBox(BaseModel):
    """Bounding box in various coordinate systems.

    Coordinates can be in different formats:
    - Absolute pixels: [x_min, y_min, width, height]
    - Normalized [0, 1]: [x_min, y_min, x_max, y_max] or [x_center, y_center, width, height]
    - COCO format: [x_min, y_min, width, height]
    - YOLO format: [x_center, y_center, width, height] normalized
    - VOC format: [x_min, y_min, x_max, y_max]
    """
    coords: List[float]
    format: str = "xywh"

    COCO: ClassVar[str] = "xywh"
    YOLO: ClassVar[str] = "cxcywh_normalized"
    VOC: ClassVar[str] = "xyxy"
    XYWH: ClassVar[str] = "xywh"
    XYXY: ClassVar[str] = "xyxy"

    def to_xyxy(self, img_width: int = 1, img_height: int = 1) -> List[float]:
        """Convert to [x_min, y_min, x_max, y_max] format."""
        if self.format == "xyxy":
            return self.coords
        elif self.format == "xywh":
            x, y, w, h = self.coords
            return [x, y, x + w, y + h]
        elif self.format == "cxcywh":
            cx, cy, w, h = self.coords
            return [cx - w/2, cy - h/2, cx + w/2, cy + h/2]
        elif self.format == "cxcywh_normalized":
            cx, cy, w, h = [c * img_width if i % 2 == 0 else c * img_height for i, c in enumerate(self.coords)]
            return [cx - w/2, cy - h/2, cx + w/2, cy + h/2]
        elif self.format == "normalized_xywh":
            x, y, w, h = [c * img_width if i % 2 == 0 else c * img_height for i, c in enumerate(self.coords)]
            return [x, y, x + w, y + h]
        elif self.format == "normalized_xyxy":
            return [c * img_width if i % 2 == 0 else c * img_height for i, c in enumerate(self.coords)]
        return self.coords

    def to_xywh(self, img_width: int = 1, img_height: int = 1) -> List[float]:
        """Convert to [x_min, y_min, width, height] format."""
        if self.format == "xywh":
            return self.coords
        xyxy = self.to_xyxy(img_width, img_height)
        return [xyxy[0], xyxy[1], xyxy[2] - xyxy[0], xyxy[3] - xyxy[1]]

    def to_cxcywh(self, img_width: int = 1, img_height: int = 1) -> List[float]:
        """Convert to [x_center, y_center, width, height] format."""
        if self.format == "cxcywh":
            return self.coords
        xywh = self.to_xywh(img_width, img_height)
        x, y, w, h = xywh
        return [x + w/2, y + h/2, w, h]

    def to_coco(self, img_width: int = 1, img_height: int = 1) -> List[float]:
        """Convert to COCO bbox format [x_min, y_min, width, height]."""
        return self.to_xywh(img_width, img_height)

    def to_yolo(self, img_width: int = 1, img_height: int = 1) -> List[float]:
        """Convert to YOLO bbox format [x_center, y_center, width, height] normalized."""
        cx, cy, w, h = self.to_cxcywh(img_width, img_height)
        return [cx/img_width, cy/img_height, w/img_width, h/img_height]

    def to_voc(self, img_width: int = 1, img_height: int = 1) -> List[float]:
        """Convert to VOC bbox format [x_min, y_min, x_max, y_max]."""
        return self.to_xyxy(img_width, img_height)

    def to_shapely(self, img_width: int = 1, img_height: int = 1) -> Any:
        """Convert to shapely Box."""
        try:
            from shapely.geometry import box
            xyxy = self.to_xyxy(img_width, img_height)
            return box(*xyxy)
        except ImportError:
            return None

    def area(self, img_width: int = 1, img_height: int = 1) -> float:
        """Calculate bounding box area."""
        x, y, w, h = self.to_xywh(img_width, img_height)
        return w * h

    def iou(self, other: "BBox", img_width: int = 1, img_height: int = 1) -> float:
        """Calculate Intersection over Union with another bbox."""
        try:
            from shapely.geometry import box
            from shapely.ops import unary_union

            box1 = self.to_shapely(img_width, img_height)
            box2 = other.to_shapely(img_width, img_height)

            if box1 is None or box2 is None:
                return 0.0

            intersection = box1.intersection(box2).area
            union = box1.union(box2).area
            return intersection / union if union > 0 else 0.0
        except ImportError:
            x1, y1, w1, h1 = self.to_xywh(img_width, img_height)
            x2, y2, w2, h2 = other.to_xywh(img_width, img_height)

            xi = max(x1, x2)
            yi = max(y1, y2)
            wi = min(x1 + w1, x2 + w2) - xi
            hi = min(y1 + h1, y2 + h2) - yi

            if wi <= 0 or hi <= 0:
                return 0.0

            intersection = wi * hi
            union = w1 * h1 + w2 * h2 - intersection
            return intersection / union if union > 0 else 0.0


class Detection(BaseModel):
    """An object detection.

    This class can represent 2D or 3D objects with bounding boxes,
    masks, and attributes.

    Args:
        id (None): the detection ID
        label (None): the label string
        bounding_box (None): a list of relative bounding box coordinates in
            ``[0, 1]`` in the following format: [x_min, y_min, width, height]
        mask (None): an instance segmentation mask for the detection within
            its bounding box
        confidence (None): a confidence in ``[0, 1]`` for the detection
        area (None): the area of the detection in pixels (normalized)
        attributes ({})
        is_crowd (False): whether this is a crowd annotation
        category_id (None): the category ID
    """
    id: Optional[int] = None
    label: str
    bounding_box: Optional[List[float]] = None
    mask: Optional[Any] = None
    mask_path: Optional[str] = None
    confidence: Optional[float] = None
    area: Optional[float] = None
    attributes: Dict[str, Any] = Field(default_factory=dict)
    is_crowd: bool = False
    category_id: Optional[int] = None

    def to_coco_dict(self, image_id: int, annotation_id: int) -> Dict[str, Any]:
        """Convert to COCO annotation dict format."""
        if self.bounding_box is None:
            raise ValueError("Bounding box is required for COCO format")

        bbox = self.bounding_box
        if len(bbox) == 4:
            x, y, w, h = bbox
            area = self.area or (w * h)
        else:
            x, y, w, h = 0, 0, 0, 0
            area = 0

        return {
            "id": annotation_id,
            "image_id": image_id,
            "category_id": self.category_id,
            "bbox": [x, y, w, h],
            "area": area,
            "iscrowd": int(self.is_crowd),
            "segmentation": [],
            "score": self.confidence,
        }

    def to_shapely(self, img_width: int = 1, img_height: int = 1) -> Any:
        """Convert bounding box to shapely.geometry.Polygon."""
        if self.bounding_box is None:
            return None
        try:
            from shapely.geometry import box
            bbox_obj = BBox(coords=self.bounding_box, format="xywh")
            return bbox_obj.to_shapely(img_width, img_height)
        except ImportError:
            return None

    def to_polyline(self, closed: bool = True) -> "Polyline":
        """Convert to Polyline representation."""
        if self.bounding_box is None:
            return Polyline(label=self.label)

        x, y, w, h = self.bounding_box
        points = [[x, y], [x + w, y], [x + w, y + h], [x, y + h]]
        if closed:
            points.append([x, y])

        return Polyline(
            label=self.label,
            points=[points],
            closed=closed,
            filled=True,
            confidence=self.confidence,
        )

    def to_keypoint(self) -> "Keypoint":
        """Convert bounding box corners to Keypoint."""
        if self.bounding_box is None:
            return Keypoint(label=self.label)

        x, y, w, h = self.bounding_box
        return Keypoint(
            label=self.label,
            points=[[x, y], [x + w, y], [x + w, y + h], [x, y + h]],
            confidence=[self.confidence] * 4 if self.confidence else None,
        )


class Detections(BaseModel):
    """A list of object detections in an image.

    Args:
        detections (None): a list of :class:`Detection` instances
    """
    detections: List[Detection] = Field(default_factory=list)

    def to_shapely(self, img_width: int = 1, img_height: int = 1) -> Any:
        """Convert all detections to shapely GeometryCollection."""
        try:
            from shapely.geometry import GeometryCollection, box
            boxes = []
            for det in self.detections:
                if det.bounding_box is not None:
                    bbox_obj = BBox(coords=det.bounding_box, format="xywh")
                    box_shape = bbox_obj.to_shapely(img_width, img_height)
                    if box_shape:
                        boxes.append(box_shape)
            if boxes:
                return GeometryCollection(boxes)
            return None
        except ImportError:
            return None

    def to_coco_dict(self, image_id: int) -> List[Dict[str, Any]]:
        """Convert to list of COCO annotation dicts."""
        annotations = []
        for ann_id, det in enumerate(self.detections, 1):
            ann_dict = det.to_coco_dict(image_id, ann_id)
            annotations.append(ann_dict)
        return annotations


class Keypoint(BaseModel):
    """A list of keypoints in an image.

    Args:
        label (None): a label for the points
        points (None): a list of ``(x, y)`` keypoints in ``[0, 1] x [0, 1]``
        confidence (None): a list of confidences in ``[0, 1]`` for each point
        skeleton (None): a list of connections between keypoints
    """
    label: Optional[str] = None
    points: List[List[float]] = Field(default_factory=list)
    confidence: Optional[List[float]] = None
    skeleton: Optional[List[List[int]]] = None

    def to_shapely(self) -> Any:
        """Convert to shapely Point/MultiPoint/LineString."""
        try:
            from shapely.geometry import Point, MultiPoint, LineString

            if not self.points:
                return None

            if len(self.points) == 1:
                return Point(self.points[0])

            if self.skeleton:
                lines = []
                for edge in self.skeleton:
                    if len(edge) == 2:
                        p1 = self.points[edge[0]]
                        p2 = self.points[edge[1]]
                        lines.append(LineString([p1, p2]))
                if lines:
                    from shapely.geometry import MultiLineString
                    return MultiLineString(lines)

            return MultiPoint([Point(p) for p in self.points])
        except ImportError:
            return None

    def to_detection(self, bbox: Optional[List[float]] = None) -> Detection:
        """Convert to Detection with bounding box covering keypoints."""
        if bbox is None and self.points:
            xs = [p[0] for p in self.points]
            ys = [p[1] for p in self.points]
            x_min, x_max = min(xs), max(xs)
            y_min, y_max = min(ys), max(ys)
            bbox = [x_min, y_min, x_max - x_min, y_max - y_min]

        return Detection(
            label=self.label,
            bounding_box=bbox,
            confidence=max(self.confidence) if self.confidence else None,
        )


class Keypoints(BaseModel):
    """A list of :class:`Keypoint` instances in an image.

    Args:
        keypoints (None): a list of :class:`Keypoint` instances
    """
    keypoints: List[Keypoint] = Field(default_factory=list)

    def to_shapely(self) -> Any:
        """Convert to shapely GeometryCollection."""
        try:
            from shapely.geometry import GeometryCollection
            geoms = [kp.to_shapely() for kp in self.keypoints]
            geoms = [g for g in geoms if g is not None]
            if geoms:
                return GeometryCollection(geoms)
            return None
        except ImportError:
            return None


class Polyline(BaseModel):
    """A set of semantically related polylines or polygons.

    Args:
        label (None): a label for the polyline
        points (None): a list of lists of ``(x, y)`` points in
            ``[0, 1] x [0, 1]`` describing the vertices of each shape
        confidence (None): a confidence in ``[0, 1]`` for the polyline
        closed (False): whether the shapes are closed (polygons)
        filled (False): whether the polyline represents polygons that should be filled
    """
    label: Optional[str] = None
    points: List[List[List[float]]] = Field(default_factory=list)
    confidence: Optional[float] = None
    closed: bool = False
    filled: bool = False

    def to_shapely(self) -> Any:
        """Convert to shapely Polygon or MultiLineString."""
        try:
            from shapely.geometry import Polygon, MultiLineString, LinearRing

            if not self.points:
                return None

            geoms = []
            for shape in self.points:
                if len(shape) < 2:
                    continue

                if self.closed and self.filled:
                    coords = shape + [shape[0]] if shape[0] != shape[-1] else shape
                    geoms.append(Polygon(coords))
                else:
                    geoms.append(LineString(shape))

            if not geoms:
                return None

            if len(geoms) == 1:
                return geoms[0]

            if self.closed and self.filled:
                from shapely.geometry import MultiPolygon
                return MultiPolygon([g for g in geoms if isinstance(g, Polygon)])
            else:
                return MultiLineString(geoms)
        except ImportError:
            return None

    def to_detection(self) -> Detection:
        """Convert to Detection by computing bounding box."""
        all_points = [p for shape in self.points for p in shape]
        if not all_points:
            return Detection(label=self.label or "unknown")

        xs = [p[0] for p in all_points]
        ys = [p[1] for p in all_points]
        x_min, x_max = min(xs), max(xs)
        y_min, y_max = min(ys), max(ys)

        return Detection(
            label=self.label,
            bounding_box=[x_min, y_min, x_max - x_min, y_max - y_min],
            confidence=self.confidence,
        )


class Polylines(BaseModel):
    """A list of polylines or polygons in an image.

    Args:
        polylines (None): a list of :class:`Polyline` instances
    """
    polylines: List[Polyline] = Field(default_factory=list)

    def to_shapely(self) -> Any:
        """Convert to shapely GeometryCollection."""
        try:
            from shapely.geometry import GeometryCollection
            geoms = [p.to_shapely() for p in self.polylines]
            geoms = [g for g in geoms if g is not None]
            if geoms:
                return GeometryCollection(geoms)
            return None
        except ImportError:
            return None


class Segmentation(BaseModel):
    """A semantic segmentation for an image.

    Args:
        mask (None): a numpy array or list with integer values encoding the semantic
            labels
        mask_path (None): the absolute path to the segmentation image on disk
    """
    mask: Optional[Any] = None
    mask_path: Optional[str] = None

    def to_shapely(self) -> Any:
        """Convert to shapely (requires rasterization first)."""
        return None

    def to_detections(self) -> Detections:
        """Convert mask to detections by finding connected components."""
        return Detections(detections=[])


class TemporalDetection(BaseModel):
    """A temporal detection in a video.

    Args:
        label (None): the label string
        support (None): the ``[first, last]`` frame numbers, inclusive
        confidence (None): a confidence in ``[0, 1]`` for the detection
    """
    label: str
    support: List[int]
    confidence: Optional[float] = None


class GeoLocation(BaseModel):
    """Location data in GeoJSON format.

    Args:
        point (None): a ``[longitude, latitude]`` point
        line (None): a line defined by coordinates
        polygon (None): a polygon defined by coordinates
    """
    point: Optional[List[float]] = None
    line: Optional[List[List[float]]] = None
    polygon: Optional[List[List[List[float]]]] = None


class Regression(BaseModel):
    """A regression value.

    Args:
        value (None): the regression value
        confidence (None): a confidence in ``[0, 1]`` for the regression
    """
    value: float
    confidence: Optional[float] = None


class NLPLabel(BaseModel):
    """Base class for NLP labels.

    Args:
        text (None): the text content
        tokens (None): a list of tokens
        spans (None): a list of character spans
    """
    text: Optional[str] = None
    tokens: Optional[List[str]] = None
    spans: Optional[List[Dict[str, Any]]] = None


class Entity(NLPLabel):
    """A named entity.

    Args:
        label (None): the entity type (e.g., PERSON, ORG, LOC)
        start (None): start character offset
        end (None): end character offset
    """
    label: str
    start: int
    end: int

    def to_shapely(self) -> Any:
        """Convert to shapely Point (position in text)."""
        try:
            from shapely.geometry import Point
            return Point(self.start, 0)
        except ImportError:
            return None


class Entities(BaseModel):
    """A list of named entities.

    Args:
        entities (None): a list of :class:`Entity` instances
    """
    entities: List[Entity] = Field(default_factory=list)


class SFTRecord(BaseModel):
    """A record for Supervised Fine-Tuning (SFT) format.

    Args:
        system_prompt (None): the system prompt
        instruction (None): the instruction
        input (None): the input text
        response (None): the expected response
        conversation_history (None): list of previous turns
    """
    system_prompt: Optional[str] = None
    instruction: Optional[str] = None
    input: Optional[str] = None
    response: Optional[str] = None
    conversation_history: Optional[List[Dict[str, str]]] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary format."""
        result = {}
        if self.system_prompt:
            result["system"] = self.system_prompt
        if self.instruction:
            result["instruction"] = self.instruction
        if self.input:
            result["input"] = self.input
        if self.response:
            result["output"] = self.response
        if self.conversation_history:
            result["conversations"] = self.conversation_history
        return result


class Message(BaseModel):
    """A single message in a conversation.

    Args:
        role: the role of the message sender (system, user, assistant)
        content: the content of the message
    """
    role: str
    content: str

    def to_dict(self) -> Dict[str, str]:
        """Convert to dictionary format compatible with ShareGPT."""
        return {"from": self.role, "value": self.content}

    @classmethod
    def from_dict(cls, data: Dict[str, str]) -> "Message":
        """Create from dictionary (supports both formats)."""
        if "from" in data:
            return cls(role=data["from"], content=data["value"])
        elif "role" in data:
            return cls(role=data["role"], content=data["content"])
        raise ValueError(f"Cannot parse message from {data}")


class Conversation(BaseModel):
    """A multi-turn conversation.

    Args:
        messages: list of messages in order
        metadata: optional metadata for the conversation
    """
    messages: List[Message] = Field(default_factory=list)
    metadata: Optional[Dict[str, Any]] = None

    def to_sharegpt(self) -> Dict[str, Any]:
        """Convert to ShareGPT format."""
        result = {
            "conversations": [msg.to_dict() for msg in self.messages]
        }
        if self.metadata:
            result.update(self.metadata)
        return result

    def to_alpaca(self) -> Dict[str, str]:
        """Convert to Alpaca format (single turn only)."""
        if len(self.messages) < 2:
            raise ValueError("Alpaca format requires at least 2 messages")

        user_msg = None
        assistant_msg = None

        for msg in self.messages:
            if msg.role == "user":
                user_msg = msg.content
            elif msg.role == "assistant":
                assistant_msg = msg.content

        if user_msg is None or assistant_msg is None:
            raise ValueError("Alpaca format requires user and assistant messages")

        return {
            "instruction": user_msg,
            "input": "",
            "output": assistant_msg
        }


class AlpacaRecord(BaseModel):
    """A record in Alpaca format.

    Standard Alpaca format used by many instruction tuning datasets.

    Args:
        instruction: the instruction/task description
        input: optional additional context
        output: the expected response
    """
    instruction: str
    input: str = ""
    output: str

    def to_sft_record(self) -> SFTRecord:
        """Convert to generic SFTRecord format."""
        return SFTRecord(
            instruction=self.instruction,
            input=self.input,
            response=self.output
        )

    def to_dict(self) -> Dict[str, str]:
        """Convert to dictionary."""
        return {
            "instruction": self.instruction,
            "input": self.input,
            "output": self.output
        }

    @classmethod
    def from_sft_record(cls, record: SFTRecord) -> "AlpacaRecord":
        """Create from generic SFTRecord."""
        return cls(
            instruction=record.instruction or "",
            input=record.input or "",
            output=record.response or ""
        )


class ShareGPTRecord(BaseModel):
    """A record in ShareGPT format.

    Multi-turn conversation format used by ShareGPT datasets.

    Args:
        conversations: list of message dictionaries or Message objects
        system_prompt: optional system prompt
        model: optional model name
        temperature: optional sampling temperature
    """
    conversations: Union[List[Message], List[Dict[str, str]]]
    system_prompt: Optional[str] = None
    model: Optional[str] = None
    temperature: Optional[float] = None

    def __init__(self, **data):
        """Initialize, converting dict messages to Message objects."""
        super().__init__(**data)
        if self.conversations and isinstance(self.conversations[0], dict):
            self.conversations = [
                Message.from_dict(m) if isinstance(m, dict) else m
                for m in data.get("conversations", [])
            ]

    def to_conversation(self) -> Conversation:
        """Convert to generic Conversation format."""
        return Conversation(
            messages=self.conversations,
            metadata={
                "system_prompt": self.system_prompt,
                "model": self.model,
                "temperature": self.temperature,
            }
        )

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        result = {
            "conversations": [
                msg.to_dict() if isinstance(msg, Message) else msg
                for msg in self.conversations
            ]
        }
        if self.system_prompt:
            result["system"] = self.system_prompt
        if self.model:
            result["model"] = self.model
        if self.temperature is not None:
            result["temperature"] = self.temperature
        return result

    @classmethod
    def from_conversation(cls, conversation: Conversation) -> "ShareGPTRecord":
        """Create from generic Conversation."""
        return cls(
            conversations=conversation.messages,
            metadata=conversation.metadata
        )


class Audio(BaseModel):
    """Audio data representation.

    Represents audio data with path reference and decoded array.

    Args:
        path: absolute path to the audio file
        bytes: raw bytes of the audio file
        array: decoded audio samples as numpy array
        sampling_rate: sampling rate in Hz
        duration: duration in seconds
        num_channels: number of audio channels
    """
    path: Optional[str] = None
    bytes: Optional[bytes] = None
    array: Optional[Any] = None
    sampling_rate: Optional[int] = None
    duration: Optional[float] = None
    num_channels: Optional[int] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        result = {}
        if self.path:
            result["path"] = self.path
        if self.bytes:
            result["bytes"] = self.bytes
        if self.sampling_rate:
            result["sampling_rate"] = self.sampling_rate
        if self.duration:
            result["duration"] = self.duration
        if self.num_channels:
            result["num_channels"] = self.num_channels
        return result


class Image(BaseModel):
    """Image data representation.

    Represents image data with path reference and decoded PIL Image.

    Args:
        path: absolute path to the image file
        bytes: raw bytes of the image file
        array: decoded image as numpy array
        mode: PIL mode (e.g., "RGB", "RGBA")
        width: image width in pixels
        height: image height in pixels
    """
    path: Optional[str] = None
    bytes: Optional[bytes] = None
    array: Optional[Any] = None
    mode: Optional[str] = None
    width: Optional[int] = None
    height: Optional[int] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        result = {}
        if self.path:
            result["path"] = self.path
        if self.bytes:
            result["bytes"] = self.bytes
        if self.mode:
            result["mode"] = self.mode
        if self.width:
            result["width"] = self.width
        if self.height:
            result["height"] = self.height
        return result


class Video(BaseModel):
    """Video data representation.

    Represents video data with path reference and metadata.

    Args:
        path: absolute path to the video file
        bytes: raw bytes of the video file
        num_frames: total number of frames
        fps: frames per second
        duration: duration in seconds
        width: frame width in pixels
        height: frame height in pixels
    """
    path: Optional[str] = None
    bytes: Optional[bytes] = None
    num_frames: Optional[int] = None
    fps: Optional[float] = None
    duration: Optional[float] = None
    width: Optional[int] = None
    height: Optional[int] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        result = {}
        if self.path:
            result["path"] = self.path
        if self.num_frames:
            result["num_frames"] = self.num_frames
        if self.fps:
            result["fps"] = self.fps
        if self.duration:
            result["duration"] = self.duration
        if self.width:
            result["width"] = self.width
        if self.height:
            result["height"] = self.height
        return result


class Text(BaseModel):
    """Text data representation.

    Represents plain text or structured text data.

    Args:
        text: the text content
        tokens: list of tokens (optional)
        language: language code (e.g., "en", "zh")
        metadata: additional metadata
    """
    text: str
    tokens: Optional[List[str]] = None
    language: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        result = {"text": self.text}
        if self.tokens:
            result["tokens"] = self.tokens
        if self.language:
            result["language"] = self.language
        if self.metadata:
            result["metadata"] = self.metadata
        return result


Label = Union[
    Classification,
    Classifications,
    Detection,
    Detections,
    Keypoint,
    Keypoints,
    Polyline,
    Polylines,
    Segmentation,
    TemporalDetection,
    GeoLocation,
    Regression,
    Entity,
    Entities,
    SFTRecord,
    AlpacaRecord,
    ShareGPTRecord,
    Conversation,
    Audio,
    Image,
    Video,
    Text,
]


class Translation(BaseModel):
    """Translation feature for fixed-language translation pairs.

    Represents translations with fixed languages per example.
    Each example has translations in all specified languages.

    Args:
        translations: dictionary mapping language codes to translated text
            e.g., {"en": "hello", "fr": "bonjour", "de": "hallo"}
    """
    translations: Dict[str, str]

    def to_dict(self) -> Dict[str, str]:
        """Convert to dictionary."""
        return self.translations

    def flatten(self) -> Dict[str, str]:
        """Flatten the translation into separate fields.

        Returns:
            Dictionary with language codes as keys
        """
        return self.translations


class TranslationVariableLanguages(BaseModel):
    """Variable-language translation feature.

    Represents translations where languages may vary per example.
    Each example has a list of (language, translation) pairs.

    Args:
        languages: list of language codes
        translations: list of translated texts (aligned with languages)
    """
    languages: List[str]
    translations: List[str]

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "language": self.languages,
            "translation": self.translations,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TranslationVariableLanguages":
        """Create from flat dictionary with language and translation arrays."""
        return cls(
            languages=data.get("language", []),
            translations=data.get("translation", []),
        )


class ClassLabel(BaseModel):
    """Class label feature for classification tasks.

    Represents a categorical label with optional names.

    Args:
        names: list of class names
        id: optional identifier
    """
    names: List[str]
    id: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {"names": self.names, "id": self.id}

    def __getitem__(self, idx: int) -> str:
        """Get class name by index."""
        return self.names[idx]

    def __len__(self) -> int:
        """Get number of classes."""
        return len(self.names)


Label = Union[
    Classification,
    Classifications,
    Detection,
    Detections,
    Keypoint,
    Keypoints,
    Polyline,
    Polylines,
    Segmentation,
    TemporalDetection,
    GeoLocation,
    Regression,
    Entity,
    Entities,
    SFTRecord,
    AlpacaRecord,
    ShareGPTRecord,
    Conversation,
    Audio,
    Image,
    Video,
    Text,
    Translation,
    TranslationVariableLanguages,
    ClassLabel,
]
