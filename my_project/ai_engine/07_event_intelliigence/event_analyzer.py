"""
Event Intelligence Analyzer (Stage 7).
Aggregates frame-level detections over time into coherent cheating events with
temporal tracking, behavior categorization, and integrity risk scoring.
"""

import logging
from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

from .config import EventIntelligenceConfig

logger = logging.getLogger(__name__)


def compute_iou(box1: List[int], box2: List[int]) -> float:
    """Compute Intersection over Union between two [x1, y1, x2, y2] bounding boxes."""
    x1 = max(box1[0], box2[0])
    y1 = max(box1[1], box2[1])
    x2 = min(box1[2], box2[2])
    y2 = min(box1[3], box2[3])

    inter_w = max(0, x2 - x1)
    inter_h = max(0, y2 - y1)
    inter_area = inter_w * inter_h

    area1 = max(0, box1[2] - box1[0]) * max(0, box1[3] - box1[1])
    area2 = max(0, box2[2] - box2[0]) * max(0, box2[3] - box2[1])
    union_area = area1 + area2 - inter_area

    if union_area <= 0:
        return 0.0
    return inter_area / union_area


@dataclass
class CheatingIncident:
    """Represents a coherent cheating or suspicious activity incident tracked over time."""

    incident_id: str
    incident_type: str
    target_class: str
    severity: str
    risk_score: float
    start_timestamp_sec: float
    end_timestamp_sec: float
    duration_sec: float
    total_frames_active: int
    peak_confidence: float
    keyframe_number: int
    bounding_box: List[int]
    is_sam2_verified: bool
    reclassified_from: Optional[str]
    description: str
    evidence_frames: List[int] = field(default_factory=list)


class EventAnalyzer:
    """Temporal tracker and event intelligence synthesizer."""

    def __init__(self, config: Optional[EventIntelligenceConfig] = None):
        self.config = config or EventIntelligenceConfig()

    def analyze_sequence(
        self,
        sam2_records: List[Dict[str, Any]],
        motion_records: Optional[List[Dict[str, Any]]] = None,
    ) -> Tuple[List[CheatingIncident], Dict[str, Any]]:
        """
        Track verified detections across frames into continuous incidents.
        Returns: (incidents_list, summary_metrics)
        """
        # Active object tracks: track_id -> dict
        active_tracks: List[Dict[str, Any]] = []
        finished_tracks: List[Dict[str, Any]] = []
        track_counter = 0

        for frame_item in sam2_records:
            f_num = frame_item["frame_number"]
            t_sec = frame_item["timestamp"]
            dets = frame_item.get("verified_detections", [])

            # Filter for suspicious objects only
            suspicious_dets = [
                d for d in dets if d["class_name"] in ["phone", "chit", "earphone", "smartwatch"]
            ]

            matched_track_indices = set()
            for d in suspicious_dets:
                bbox = d["bbox"]
                cname = d["class_name"]
                conf = d["confidence"]

                # Find best matching active track
                best_match_idx = None
                best_iou = self.config.iou_track_threshold

                for idx, trk in enumerate(active_tracks):
                    if idx in matched_track_indices:
                        continue
                    if trk["class_name"] != cname:
                        continue
                    # Check time gap
                    if (t_sec - trk["last_seen_time"]) > self.config.max_event_gap_seconds:
                        continue

                    iou = compute_iou(bbox, trk["last_bbox"])
                    if iou > best_iou:
                        best_iou = iou
                        best_match_idx = idx

                if best_match_idx is not None:
                    # Update existing track
                    trk = active_tracks[best_match_idx]
                    trk["last_seen_time"] = t_sec
                    trk["last_bbox"] = bbox
                    trk["frames"].append(f_num)
                    trk["confidences"].append(conf)
                    if conf > trk["peak_confidence"]:
                        trk["peak_confidence"] = conf
                        trk["keyframe"] = f_num
                        trk["keyframe_bbox"] = bbox
                    matched_track_indices.add(best_match_idx)
                else:
                    # Start new track
                    track_counter += 1
                    active_tracks.append({
                        "track_id": f"TRK-{track_counter:04d}",
                        "class_name": cname,
                        "start_time": t_sec,
                        "last_seen_time": t_sec,
                        "frames": [f_num],
                        "confidences": [conf],
                        "peak_confidence": conf,
                        "keyframe": f_num,
                        "keyframe_bbox": bbox,
                        "last_bbox": bbox,
                        "is_reclassified": d.get("is_reclassified", False),
                        "original_class": d.get("original_detr_class"),
                    })

            # Check for stale active tracks
            still_active = []
            for idx, trk in enumerate(active_tracks):
                if idx not in matched_track_indices and (t_sec - trk["last_seen_time"]) > self.config.max_event_gap_seconds:
                    finished_tracks.append(trk)
                else:
                    still_active.append(trk)
            active_tracks = still_active

        # Move remaining active tracks to finished
        finished_tracks.extend(active_tracks)

        # Convert tracks to CheatingIncidents
        incidents: List[CheatingIncident] = []
        inc_counter = 0

        for trk in finished_tracks:
            if len(trk["frames"]) < self.config.min_incident_frames:
                continue

            inc_counter += 1
            cname = trk["class_name"]
            base_risk = self.config.class_risk_weights.get(cname, 70.0)
            duration = max(0.2, trk["last_seen_time"] - trk["start_time"])
            peak_conf = trk["peak_confidence"]

            # Compute incident risk score (0 - 100)
            risk_score = min(100.0, (base_risk * 0.75) + (peak_conf * 25.0))

            # Incident type mapping
            if cname == "phone":
                inc_type = "UNAUTHORIZED_PHONE_USAGE"
                desc = f"Student detected accessing mobile device during active examination."
            elif cname == "chit":
                inc_type = "CHIT_CONCEALMENT_OR_USAGE"
                desc = f"Paper cheat sheet detected in candidate workspace."
            elif cname == "earphone":
                inc_type = "UNAUTHORIZED_AUDIO_COMMUNICATION"
                desc = f"Wireless communication earphone detected."
            elif cname == "smartwatch":
                inc_type = "UNAUTHORIZED_SMART_DEVICE"
                desc = f"Digital smartwatch detected on desk/wrist."
            else:
                inc_type = "GENERAL_EXAM_ANOMALY"
                desc = f"Suspicious object ({cname}) detected."

            if trk["is_reclassified"]:
                desc += f" (SAM 2 verified & disambiguated from {trk['original_class']})."

            # Severity classification
            if risk_score >= self.config.critical_threshold:
                severity = "CRITICAL"
            elif risk_score >= self.config.high_threshold:
                severity = "HIGH"
            elif risk_score >= self.config.medium_threshold:
                severity = "MEDIUM"
            else:
                severity = "LOW"

            incident = CheatingIncident(
                incident_id=f"INC-{inc_counter:04d}",
                incident_type=inc_type,
                target_class=cname,
                severity=severity,
                risk_score=round(risk_score, 1),
                start_timestamp_sec=round(trk["start_time"], 2),
                end_timestamp_sec=round(trk["last_seen_time"], 2),
                duration_sec=round(duration, 2),
                total_frames_active=len(trk["frames"]),
                peak_confidence=round(peak_conf, 3),
                keyframe_number=trk["keyframe"],
                bounding_box=trk["keyframe_bbox"],
                is_sam2_verified=True,
                reclassified_from=trk["original_class"] if trk["is_reclassified"] else None,
                description=desc,
                evidence_frames=trk["frames"],
            )
            incidents.append(incident)

        # Sort incidents by start timestamp
        incidents.sort(key=lambda x: x.start_timestamp_sec)

        # Sequence-level risk assessment
        max_risk = max([inc.risk_score for inc in incidents], default=0.0)
        overall_severity = "CLEAR"
        if max_risk >= self.config.critical_threshold:
            overall_severity = "CRITICAL"
        elif max_risk >= self.config.high_threshold:
            overall_severity = "HIGH"
        elif max_risk >= self.config.medium_threshold:
            overall_severity = "MEDIUM"
        elif incidents:
            overall_severity = "LOW"

        summary = {
            "total_incidents_detected": len(incidents),
            "overall_hall_integrity_risk_score": round(max_risk, 1),
            "hall_risk_severity": overall_severity,
            "incidents_by_severity": {
                "CRITICAL": sum(1 for inc in incidents if inc.severity == "CRITICAL"),
                "HIGH": sum(1 for inc in incidents if inc.severity == "HIGH"),
                "MEDIUM": sum(1 for inc in incidents if inc.severity == "MEDIUM"),
                "LOW": sum(1 for inc in incidents if inc.severity == "LOW"),
            },
            "incidents_by_type": {},
        }
        for inc in incidents:
            summary["incidents_by_type"][inc.incident_type] = (
                summary["incidents_by_type"].get(inc.incident_type, 0) + 1
            )

        return incidents, summary
