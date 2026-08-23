"""
08_segmentation: Unified scene segmentation, visual HUD overlays, and composite video analytics stage.
"""

from .config import SegmentationConfig
from .scene_segmenter import SceneSegmenter
from .segmentation_pipeline import run_segmentation_stage

__all__ = [
    "SegmentationConfig",
    "SceneSegmenter",
    "run_segmentation_stage",
]
