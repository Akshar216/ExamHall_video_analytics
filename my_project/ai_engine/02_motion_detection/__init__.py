"""
02_motion_detection: Motion detection and movement region extraction for CCTV exam feeds.
"""

from .config import MotionDetectionConfig
from .motion_detector import (
    MotionDetector,
    MotionFrameResult,
    merge_bounding_boxes,
)

__all__ = [
    "MotionDetectionConfig",
    "MotionDetector",
    "MotionFrameResult",
    "merge_bounding_boxes",
]
