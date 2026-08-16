import time
import random
import logging
from typing import Dict, Any, List, Optional
from .base import (
    BaseAIEngineAdapter,
    AIEngineResult,
    DetectionResult,
    IncidentCandidate,
    BoundingBox,
)
from services.video_processing.metadata import VideoMetadataService

logger = logging.getLogger(__name__)


class MockAIEngineAdapter(BaseAIEngineAdapter):
    """
    Realistic Mock AI Video Intelligence Engine.
    Simulates RF-DETR object detection and SAM2 spatio-temporal tracking for offline hackathon demos.
    Generates realistic examination hall incidents and bounding boxes.
    """

    def __init__(self, version: str = "RF-DETR-SAM2-v2.4.0-mock"):
        self.version = version

    def process_video(
        self,
        video_path: str,
        config: Optional[Dict[str, Any]] = None,
        progress_callback: Optional[callable] = None
    ) -> AIEngineResult:
        config = config or {}
        confidence_threshold = config.get('confidence_threshold', 0.60)
        enabled_types = config.get('detection_types', [
            'PERSON', 'MOBILE_PHONE', 'UNAUTHORIZED_OBJECT', 'ABNORMAL_MOVEMENT', 'SUSPICIOUS_INTERACTION'
        ])

        # Extract or estimate duration & fps
        meta = VideoMetadataService.extract_metadata(video_path)
        duration = max(30.0, meta.get('duration', 120.0))
        fps = meta.get('fps', 30.0)

        logger.info(f"[MockAIEngine] Starting analysis on '{video_path}' (Duration: {duration}s, FPS: {fps})")

        # Simulate progressive processing updates
        steps = [15, 35, 60, 85, 100]
        for step in steps:
            if progress_callback:
                progress_callback(step)
            # Brief sleep to simulate real-time processing feedback in live demos
            time.sleep(0.05)

        detections: List[DetectionResult] = []
        incidents: List[IncidentCandidate] = []

        # 1. Base seated persons (student grid)
        seats = [
            ("Seat A1", "TRK-P01", 180.0, 240.0),
            ("Seat A2", "TRK-P02", 420.0, 240.0),
            ("Seat A3", "TRK-P03", 660.0, 240.0),
            ("Seat B1", "TRK-P04", 180.0, 480.0),
            ("Seat B2", "TRK-P05", 420.0, 480.0),
            ("Seat B3", "TRK-P06", 660.0, 480.0),
            ("Seat B4", "TRK-P07", 900.0, 480.0),
            ("Seat C1", "TRK-P08", 180.0, 720.0),
            ("Seat C2", "TRK-P09", 420.0, 720.0),
            ("Seat C3", "TRK-P10", 660.0, 720.0),
        ]

        # Generate sample frame detections for seated students
        if 'PERSON' in enabled_types:
            sample_timestamps = [5.0, 15.0, 30.0, 45.0, 60.0, 75.0, 90.0, 105.0]
            sample_timestamps = [t for t in sample_timestamps if t < duration]
            for t in sample_timestamps:
                frame_num = int(t * fps)
                for label, trk_id, cx, cy in seats[:6]:
                    detections.append(
                        DetectionResult(
                            detection_type='PERSON',
                            confidence=round(random.uniform(0.92, 0.98), 4),
                            timestamp_seconds=t,
                            frame_number=frame_num,
                            bounding_box=BoundingBox(x=cx - 60, y=cy - 90, width=120, height=180),
                            tracking_id=trk_id,
                            roi_label=label,
                            metadata={'posture': 'normal_seated', 'head_pose_yaw': round(random.uniform(-10, 10), 1)},
                        )
                    )

        # 2. Synthetic Suspicious Events
        # Incident 1: Mobile Phone under desk at Seat B4
        if 'MOBILE_PHONE' in enabled_types and duration >= 25.0:
            start_t = 12.5
            end_t = min(duration - 2.0, 24.8)
            related_indices = []

            for offset in [0.0, 2.5, 5.0, 7.5, 10.0]:
                curr_t = start_t + offset
                if curr_t <= end_t:
                    idx = len(detections)
                    related_indices.append(idx)
                    detections.append(
                        DetectionResult(
                            detection_type='MOBILE_PHONE',
                            confidence=round(random.uniform(0.91, 0.96), 4),
                            timestamp_seconds=curr_t,
                            frame_number=int(curr_t * fps),
                            bounding_box=BoundingBox(x=915.0, y=520.0, width=45.0, height=75.0),
                            tracking_id="TRK-OBJ-01",
                            roi_label="Seat B4",
                            metadata={
                                'screen_glow_detected': True,
                                'sub_category': 'smartphone_in_lap',
                                'sam2_mask_area': 3420,
                            },
                        )
                    )

            incidents.append(
                IncidentCandidate(
                    incident_type='MOBILE_PHONE',
                    start_timestamp=start_t,
                    end_timestamp=end_t,
                    confidence=0.94,
                    description="Student at Seat B4 concealed and operated a mobile smartphone under the examination desk.",
                    related_detection_indices=related_indices,
                    metadata={
                        'target_seat': 'Seat B4',
                        'device_orientation': 'vertical_handheld',
                        'anomaly_vector': 'lap_screen_illumination',
                    },
                )
            )

        # Incident 2: Unauthorized Material / Cheat Notes at Seat C2
        if 'UNAUTHORIZED_OBJECT' in enabled_types and duration >= 45.0:
            start_t = 32.0
            end_t = min(duration - 2.0, 44.5)
            related_indices = []

            for offset in [0.0, 3.0, 6.0, 9.0]:
                curr_t = start_t + offset
                if curr_t <= end_t:
                    idx = len(detections)
                    related_indices.append(idx)
                    detections.append(
                        DetectionResult(
                            detection_type='UNAUTHORIZED_OBJECT',
                            confidence=round(random.uniform(0.86, 0.92), 4),
                            timestamp_seconds=curr_t,
                            frame_number=int(curr_t * fps),
                            bounding_box=BoundingBox(x=435.0, y=740.0, width=55.0, height=40.0),
                            tracking_id="TRK-OBJ-02",
                            roi_label="Seat C2",
                            metadata={
                                'object_classification': 'cheat_sheet_slip',
                                'unauthorized_paper_detected': True,
                            },
                        )
                    )

            incidents.append(
                IncidentCandidate(
                    incident_type='UNAUTHORIZED_OBJECT',
                    start_timestamp=start_t,
                    end_timestamp=end_t,
                    confidence=0.89,
                    description="Unauthorized paper notes / formula sheet detected beneath the question booklet at Seat C2.",
                    related_detection_indices=related_indices,
                    metadata={'target_seat': 'Seat C2', 'material_type': 'printed_slip'},
                )
            )

        # Incident 3: Abnormal Movement / Excessive Peeking at Seat A3
        if 'ABNORMAL_MOVEMENT' in enabled_types and duration >= 70.0:
            start_t = 58.0
            end_t = min(duration - 2.0, 72.0)
            related_indices = []

            for offset in [0.0, 3.5, 7.0, 11.0]:
                curr_t = start_t + offset
                if curr_t <= end_t:
                    idx = len(detections)
                    related_indices.append(idx)
                    detections.append(
                        DetectionResult(
                            detection_type='ABNORMAL_MOVEMENT',
                            confidence=round(random.uniform(0.83, 0.89), 4),
                            timestamp_seconds=curr_t,
                            frame_number=int(curr_t * fps),
                            bounding_box=BoundingBox(x=620.0, y=170.0, width=130.0, height=170.0),
                            tracking_id="TRK-P03",
                            roi_label="Seat A3",
                            metadata={
                                'head_pose_yaw': 68.5,
                                'peeking_duration_seconds': 14.0,
                                'target_neighbor_seat': 'Seat A2',
                            },
                        )
                    )

            incidents.append(
                IncidentCandidate(
                    incident_type='ABNORMAL_MOVEMENT',
                    start_timestamp=start_t,
                    end_timestamp=end_t,
                    confidence=0.85,
                    description="Sustained abnormal head turning (>65 degrees) towards neighboring candidate at Seat A2.",
                    related_detection_indices=related_indices,
                    metadata={'target_seat': 'Seat A3', 'neighbor_target': 'Seat A2'},
                )
            )

        # Incident 4: Suspicious Interaction / Passing material between Seat B2 and B3
        if 'SUSPICIOUS_INTERACTION' in enabled_types and duration >= 95.0:
            start_t = 82.0
            end_t = min(duration - 2.0, 94.5)
            related_indices = []

            for offset in [0.0, 3.0, 6.0, 9.0]:
                curr_t = start_t + offset
                if curr_t <= end_t:
                    idx = len(detections)
                    related_indices.append(idx)
                    detections.append(
                        DetectionResult(
                            detection_type='SUSPICIOUS_INTERACTION',
                            confidence=round(random.uniform(0.88, 0.94), 4),
                            timestamp_seconds=curr_t,
                            frame_number=int(curr_t * fps),
                            bounding_box=BoundingBox(x=520.0, y=470.0, width=110.0, height=80.0),
                            tracking_id="TRK-INT-01",
                            roi_label="Aisle B2-B3",
                            metadata={
                                'interaction_type': 'hand_exchange',
                                'involved_tracks': ['TRK-P05', 'TRK-P06'],
                            },
                        )
                    )

            incidents.append(
                IncidentCandidate(
                    incident_type='SUSPICIOUS_INTERACTION',
                    start_timestamp=start_t,
                    end_timestamp=end_t,
                    confidence=0.91,
                    description="Physical item exchange / suspicious hand interaction detected across aisle between Seat B2 and Seat B3.",
                    related_detection_indices=related_indices,
                    metadata={'involved_seats': ['Seat B2', 'Seat B3']},
                )
            )

        # Filter detections by confidence threshold
        filtered_detections = [d for d in detections if d.confidence >= confidence_threshold]

        logger.info(
            f"[MockAIEngine] Analysis complete: {len(filtered_detections)} detections, {len(incidents)} incidents generated."
        )

        return AIEngineResult(
            video_id=config.get('video_id', 'mock-video-id'),
            engine_version=self.version,
            status='SUCCESS',
            detections=filtered_detections,
            incidents=incidents,
            metadata={
                'total_frames_analyzed': int(duration * fps),
                'fps': fps,
                'duration_seconds': duration,
                'models_used': ['RF-DETR-Exam-Detection', 'SAM2-Temporal-Segmentation', 'Pose-HeadYaw-Estimator'],
            },
        )

    def detect_objects(self, frame_or_path: Any, config: Optional[Dict[str, Any]] = None) -> List[DetectionResult]:
        return [
            DetectionResult(
                detection_type='PERSON',
                confidence=0.96,
                timestamp_seconds=1.0,
                frame_number=30,
                bounding_box=BoundingBox(x=200, y=200, width=100, height=150),
                tracking_id="TRK-P01",
                roi_label="Seat A1",
            )
        ]

    def track_objects(self, detections: List[DetectionResult], config: Optional[Dict[str, Any]] = None) -> List[DetectionResult]:
        return detections

    def detect_events(self, tracked_objects: List[DetectionResult], config: Optional[Dict[str, Any]] = None) -> List[IncidentCandidate]:
        return []
