import urllib.request
import json
import logging
from typing import Dict, Any, List, Optional
from .base import (
    BaseAIEngineAdapter,
    AIEngineResult,
    DetectionResult,
    IncidentCandidate,
    BoundingBox,
)

logger = logging.getLogger(__name__)


class HttpAIEngineAdapter(BaseAIEngineAdapter):
    """
    HTTP REST Client Adapter to interface with an external or local AI Video Intelligence Microservice.
    Supports RF-DETR + SAM2 inference servers.
    """

    def __init__(self, base_url: str, timeout_seconds: int = 300, version: str = "RF-DETR-SAM2-v2.4.0"):
        self.base_url = base_url.rstrip('/')
        self.timeout_seconds = timeout_seconds
        self.version = version

    def process_video(
        self,
        video_path: str,
        config: Optional[Dict[str, Any]] = None,
        progress_callback: Optional[callable] = None
    ) -> AIEngineResult:
        payload = {
            'video_path': video_path,
            'config': config or {},
        }
        data_bytes = json.dumps(payload).encode('utf-8')
        req = urllib.request.Request(
            f"{self.base_url}/process",
            data=data_bytes,
            headers={'Content-Type': 'application/json'}
        )

        try:
            with urllib.request.urlopen(req, timeout=self.timeout_seconds) as response:
                res_data = json.loads(response.read().decode('utf-8'))
                return self._parse_engine_response(res_data)
        except Exception as e:
            logger.error(f"[HttpAIEngineAdapter] Remote AI engine request failed: {e}")
            raise RuntimeError(f"AI Engine communication error: {str(e)}") from e

    def detect_objects(self, frame_or_path: Any, config: Optional[Dict[str, Any]] = None) -> List[DetectionResult]:
        return []

    def track_objects(self, detections: List[DetectionResult], config: Optional[Dict[str, Any]] = None) -> List[DetectionResult]:
        return detections

    def detect_events(self, tracked_objects: List[DetectionResult], config: Optional[Dict[str, Any]] = None) -> List[IncidentCandidate]:
        return []

    def _parse_engine_response(self, res_data: Dict[str, Any]) -> AIEngineResult:
        raw_detections = res_data.get('detections', [])
        detections = []
        for d in raw_detections:
            bbox_data = d.get('bounding_box', {})
            bbox = BoundingBox(
                x=float(bbox_data.get('x', 0)),
                y=float(bbox_data.get('y', 0)),
                width=float(bbox_data.get('width', 0)),
                height=float(bbox_data.get('height', 0)),
            )
            detections.append(
                DetectionResult(
                    detection_type=d.get('detection_type', 'OTHER'),
                    confidence=float(d.get('confidence', 0.0)),
                    timestamp_seconds=float(d.get('timestamp_seconds', 0.0)),
                    frame_number=int(d.get('frame_number', 0)),
                    bounding_box=bbox,
                    tracking_id=d.get('tracking_id', ''),
                    roi_label=d.get('roi_label', ''),
                    metadata=d.get('metadata', {}),
                )
            )

        raw_incidents = res_data.get('incidents', [])
        incidents = []
        for inc in raw_incidents:
            incidents.append(
                IncidentCandidate(
                    incident_type=inc.get('incident_type', 'OTHER'),
                    start_timestamp=float(inc.get('start_timestamp', 0.0)),
                    end_timestamp=float(inc.get('end_timestamp', 0.0)),
                    confidence=float(inc.get('confidence', 0.0)),
                    description=inc.get('description', ''),
                    risk_score=inc.get('risk_score'),
                    related_detection_indices=inc.get('related_detection_indices', []),
                    metadata=inc.get('metadata', {}),
                )
            )

        return AIEngineResult(
            video_id=res_data.get('video_id', ''),
            engine_version=res_data.get('engine_version', self.version),
            status=res_data.get('status', 'SUCCESS'),
            detections=detections,
            incidents=incidents,
            metadata=res_data.get('metadata', {}),
        )
