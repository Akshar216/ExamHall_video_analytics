from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional


@dataclass
class BoundingBox:
    x: float
    y: float
    width: float
    height: float

    def to_dict(self) -> Dict[str, float]:
        return {
            'x': round(self.x, 2),
            'y': round(self.y, 2),
            'width': round(self.width, 2),
            'height': round(self.height, 2),
        }


@dataclass
class DetectionResult:
    detection_type: str
    confidence: float
    timestamp_seconds: float
    frame_number: int
    bounding_box: BoundingBox
    tracking_id: str = ""
    roi_label: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            'detection_type': self.detection_type,
            'confidence': round(self.confidence, 4),
            'timestamp_seconds': round(self.timestamp_seconds, 2),
            'frame_number': self.frame_number,
            'bounding_box': self.bounding_box.to_dict(),
            'tracking_id': self.tracking_id,
            'roi_label': self.roi_label,
            'metadata': self.metadata,
        }


@dataclass
class IncidentCandidate:
    incident_type: str
    start_timestamp: float
    end_timestamp: float
    confidence: float
    description: str
    risk_score: Optional[int] = None
    related_detection_indices: List[int] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class AIEngineResult:
    video_id: str
    engine_version: str
    status: str
    detections: List[DetectionResult] = field(default_factory=list)
    incidents: List[IncidentCandidate] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)


class BaseAIEngineAdapter(ABC):
    """
    Abstract AI Engine Adapter interface.
    Decouples Django API from computer vision engines (RF-DETR, SAM2, YOLOv8).
    """

    @abstractmethod
    def process_video(
        self,
        video_path: str,
        config: Optional[Dict[str, Any]] = None,
        progress_callback: Optional[callable] = None
    ) -> AIEngineResult:
        """
        Runs full video intelligence pipeline over video file.
        """
        pass

    @abstractmethod
    def detect_objects(self, frame_or_path: Any, config: Optional[Dict[str, Any]] = None) -> List[DetectionResult]:
        """Runs object detection (RF-DETR / YOLO) on a single frame."""
        pass

    @abstractmethod
    def track_objects(self, detections: List[DetectionResult], config: Optional[Dict[str, Any]] = None) -> List[DetectionResult]:
        """Tracks detected persons and objects across temporal frames."""
        pass

    @abstractmethod
    def detect_events(self, tracked_objects: List[DetectionResult], config: Optional[Dict[str, Any]] = None) -> List[IncidentCandidate]:
        """Synthesizes high-level exam irregularity incidents from temporal detections."""
        pass
