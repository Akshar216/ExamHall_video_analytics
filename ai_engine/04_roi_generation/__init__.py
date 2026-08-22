"""
04_roi_generation: Region of Interest (ROI) generation, clustering, and boundary padding module.
"""

from .config import ROIGenerationConfig
from .roi_generator import (
    FrameROIResult,
    ROIDefinition,
    ROIGenerator,
    cluster_nearby_boxes,
)

__all__ = [
    "ROIGenerationConfig",
    "ROIGenerator",
    "ROIDefinition",
    "FrameROIResult",
    "cluster_nearby_boxes",
]
