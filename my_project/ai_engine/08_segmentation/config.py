"""
Configuration for Stage 8: Unified Scene Segmentation & Visual Analytics.
"""

from dataclasses import dataclass


@dataclass
class SegmentationConfig:
    """Configuration dataclass for unified visual analytics rendering and video compilation."""

    render_motion_vectors: bool = True
    render_rois: bool = True
    render_sam2_masks: bool = True
    render_hud_banner: bool = True
    export_composite_video: bool = True
    output_video_fps: float = 5.0
    mask_alpha: float = 0.40
    save_individual_frames: bool = True
