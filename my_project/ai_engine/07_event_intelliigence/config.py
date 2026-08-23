"""
Configuration for Stage 7: Event Intelligence and Cheating Behavior Analysis.
"""

from dataclasses import dataclass, field
from typing import Dict


@dataclass
class EventIntelligenceConfig:
    """Configuration dataclass for temporal event intelligence analysis."""

    min_incident_frames: int = 1
    max_event_gap_seconds: float = 3.0
    iou_track_threshold: float = 0.25

    # Risk penalty per verified cheating aid
    class_risk_weights: Dict[str, float] = field(
        default_factory=lambda: {
            "phone": 95.0,
            "chit": 90.0,
            "smartwatch": 80.0,
            "earphone": 85.0,
            "person": 0.0,
        }
    )

    # Risk thresholds
    critical_threshold: float = 85.0
    high_threshold: float = 65.0
    medium_threshold: float = 40.0
