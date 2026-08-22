"""
Configuration module for 01_preprocessing stage.
Defines parameters for video frame extraction, sampling rates, resolution,
color management, optional enhancements, and caching/resume behavior.
"""

from dataclasses import dataclass, field
from typing import Optional, Tuple
from pathlib import Path


@dataclass
class PreprocessingConfig:
    """Configuration settings for video frame extraction and preprocessing."""

    # Target extraction frame rate (FPS). If None or <= 0, extracts at native video FPS.
    target_fps: Optional[float] = 2.0

    # Max frames to extract (useful for debugging/testing). None = all frames.
    max_frames: Optional[int] = None

    # Temporal range in seconds. None for end_time_sec means until end of video.
    start_time_sec: float = 0.0
    end_time_sec: Optional[float] = None

    # Frame image format and quality
    output_format: str = "jpg"  # "jpg", "png"
    jpeg_quality: int = 95  # 1-100 (for jpg)

    # Resolution constraints (None preserves original aspect ratio and dimensions)
    max_dimension: Optional[int] = None  # e.g., 1920 to downscale oversized 4K if needed
    preserve_aspect_ratio: bool = True

    # Color & Enhancement Options (Optional preprocessing)
    convert_to_rgb: bool = False  # If True, saves RGB; default False (standard BGR for OpenCV imwrite)
    apply_clahe: bool = False  # Contrast Limited Adaptive Histogram Equalization
    clahe_clip_limit: float = 2.0
    clahe_tile_grid_size: Tuple[int, int] = (8, 8)

    # Resume & Caching behavior
    resume: bool = True  # Skip existing extracted frames if metadata matches
    overwrite: bool = False  # Force re-extraction even if output exists

    # Directory defaults
    default_output_root: str = "outputs/01_preprocessing"

    def to_dict(self) -> dict:
        """Convert config to dictionary representation."""
        return {
            "target_fps": self.target_fps,
            "max_frames": self.max_frames,
            "start_time_sec": self.start_time_sec,
            "end_time_sec": self.end_time_sec,
            "output_format": self.output_format,
            "jpeg_quality": self.jpeg_quality,
            "max_dimension": self.max_dimension,
            "preserve_aspect_ratio": self.preserve_aspect_ratio,
            "convert_to_rgb": self.convert_to_rgb,
            "apply_clahe": self.apply_clahe,
            "clahe_clip_limit": self.clahe_clip_limit,
            "clahe_tile_grid_size": list(self.clahe_tile_grid_size),
            "resume": self.resume,
            "overwrite": self.overwrite,
            "default_output_root": self.default_output_root,
        }
