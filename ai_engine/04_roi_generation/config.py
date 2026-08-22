"""
Configuration module for 04_roi_generation stage.
Defines parameters for ROI clustering, boundary expansion/padding,
area filtering, aspect ratio constraints, and fallback strategies.
"""

from dataclasses import dataclass, field
from typing import Optional, Tuple


@dataclass
class ROIGenerationConfig:
    """Configuration settings for Region of Interest (ROI) generation."""

    # Proportional padding around detected motion regions (e.g. 0.15 = 15% expansion)
    padding_ratio: float = 0.15

    # Absolute padding bounds in pixels
    min_padding_px: int = 20
    max_padding_px: int = 150

    # Cluster distance threshold in pixels (merges nearby motion regions closer than N pixels)
    cluster_distance_threshold: int = 40

    # ROI area filtering (in pixels)
    min_roi_area: int = 1200
    max_roi_area_ratio: float = 0.98  # Rejects ROI if it's already basically the entire frame

    # Maximum number of ROIs to keep per frame (highest motion density/area prioritized)
    max_rois_per_frame: int = 10

    # Fallback to full frame [0, 0, W, H] if no motion is detected in a frame
    fallback_to_full_frame: bool = False

    # Optional visual debugging
    save_annotated_rois: bool = False

    # Default output directory
    default_output_root: str = "outputs/04_roi_generation"

    def to_dict(self) -> dict:
        """Convert config to dictionary representation."""
        return {
            "padding_ratio": self.padding_ratio,
            "min_padding_px": self.min_padding_px,
            "max_padding_px": self.max_padding_px,
            "cluster_distance_threshold": self.cluster_distance_threshold,
            "min_roi_area": self.min_roi_area,
            "max_roi_area_ratio": self.max_roi_area_ratio,
            "max_rois_per_frame": self.max_rois_per_frame,
            "fallback_to_full_frame": self.fallback_to_full_frame,
            "save_annotated_rois": self.save_annotated_rois,
            "default_output_root": self.default_output_root,
        }
