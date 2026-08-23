"""
Configuration module for 03_motion_estimation stage.
Defines parameters for optical flow computation, motion vector grid sampling,
velocity thresholds, and noise filtering.
"""

from dataclasses import dataclass, field
from typing import Optional, Tuple


@dataclass
class MotionEstimationConfig:
    """Configuration settings for motion estimation & optical flow."""

    # Optical flow algorithm: "DIS" (Dense Inverse Search, fast & accurate), "FARNEBACK", or "LUCAS_KANADE"
    method: str = "DIS"

    # DIS Optical Flow preset: "FAST" (0), "MEDIUM" (1), "ULTRAFAST" (2)
    dis_preset: str = "FAST"

    # Farneback parameters (if method="FARNEBACK")
    pyr_scale: float = 0.5
    levels: int = 3
    winsize: int = 15
    iterations: int = 3
    poly_n: int = 5
    poly_sigma: float = 1.2

    # Motion filtering thresholds (in pixels per frame)
    min_magnitude_threshold: float = 0.8  # Prunes static jitter below 0.8 px
    max_magnitude_threshold: float = 120.0  # Prunes sudden global scene flash/glare

    # Vector sampling grid step (samples vectors at every Nth pixel inside motion regions)
    vector_grid_step: int = 16

    # Region validation
    filter_static_regions: bool = True  # Drops motion regions if internal optical flow magnitude is near 0
    min_active_pixel_ratio: float = 0.05  # At least 5% of region pixels must exceed min magnitude

    # Default output directory
    default_output_root: str = "outputs/03_motion_estimation"

    def to_dict(self) -> dict:
        """Convert config to dictionary representation."""
        return {
            "method": self.method,
            "dis_preset": self.dis_preset,
            "min_magnitude_threshold": self.min_magnitude_threshold,
            "max_magnitude_threshold": self.max_magnitude_threshold,
            "vector_grid_step": self.vector_grid_step,
            "filter_static_regions": self.filter_static_regions,
            "min_active_pixel_ratio": self.min_active_pixel_ratio,
            "default_output_root": self.default_output_root,
        }
