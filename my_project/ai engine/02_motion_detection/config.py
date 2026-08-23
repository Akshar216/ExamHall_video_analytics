"""
Configuration module for 02_motion_detection stage.
Defines parameters for background subtraction algorithms, morphological filtering,
noise suppression, and minimum region sizing.
"""

from dataclasses import dataclass, field
from typing import Optional, Tuple


@dataclass
class MotionDetectionConfig:
    """Configuration settings for motion detection."""

    # Motion detection algorithm: "MOG2", "KNN", or "FRAME_DIFF"
    method: str = "MOG2"

    # Background Subtractor parameters (MOG2 / KNN)
    history: int = 200
    var_threshold: float = 36.0  # MOG2 variance threshold
    dist2_threshold: float = 400.0  # KNN distance threshold
    detect_shadows: bool = False  # Shadow detection (marks shadows as 127, motion as 255)
    learning_rate: float = -1.0  # -1 = auto adaptive learning rate

    # Pre-processing noise filtering
    gaussian_blur_kernel: Tuple[int, int] = (5, 5)
    gaussian_blur_sigma: float = 0.0

    # Morphological filtering (bridges gaps in detected person/object motion)
    morph_kernel_size: Tuple[int, int] = (9, 9)
    morph_iterations: int = 3

    # Region filtering
    min_region_area: int = 400  # Minimum contour area in pixels to count as motion
    max_region_area_ratio: float = 0.95  # Reject full-frame global flash/light switch (>95% frame)

    # Box merging (merges closely adjacent or overlapping motion blobs)
    merge_overlapping_boxes: bool = True
    merge_iou_threshold: float = 0.15
    box_padding_px: int = 20  # Padding added to each bounding box to ensure objects are fully captured

    # Optional visual debugging
    save_motion_masks: bool = False
    save_annotated_frames: bool = False

    # Exclusion zones (list of [x1, y1, x2, y2] to ignore, e.g. for timestamps)
    exclusion_zones: list = field(default_factory=list)

    # Default output directory
    default_output_root: str = "outputs/02_motion_detection"

    def to_dict(self) -> dict:
        """Convert config to dictionary representation."""
        return {
            "method": self.method,
            "history": self.history,
            "var_threshold": self.var_threshold,
            "dist2_threshold": self.dist2_threshold,
            "detect_shadows": self.detect_shadows,
            "learning_rate": self.learning_rate,
            "gaussian_blur_kernel": list(self.gaussian_blur_kernel),
            "gaussian_blur_sigma": self.gaussian_blur_sigma,
            "morph_kernel_size": list(self.morph_kernel_size),
            "morph_iterations": self.morph_iterations,
            "min_region_area": self.min_region_area,
            "max_region_area_ratio": self.max_region_area_ratio,
            "merge_overlapping_boxes": self.merge_overlapping_boxes,
            "merge_iou_threshold": self.merge_iou_threshold,
            "box_padding_px": self.box_padding_px,
            "save_motion_masks": self.save_motion_masks,
            "save_annotated_frames": self.save_annotated_frames,
            "default_output_root": self.default_output_root,
        }
