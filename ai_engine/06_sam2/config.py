"""
Configuration for Stage 6: SAM 2 Instance Segmentation & Pixel Verification.
"""

from dataclasses import dataclass
from typing import Optional


@dataclass
class SAM2Config:
    """Configuration dataclass for SAM 2 segmentation and pixel-by-pixel cross-verification."""

    model_type: str = "sam2_hiera_tiny"
    device: str = "auto"
    mask_threshold: float = 0.50
    min_mask_area: int = 40
    verify_pixel_properties: bool = True
    save_annotated_masks: bool = True
    mask_alpha: float = 0.45

    # Pixel analysis thresholds for Chit vs Phone disambiguation
    whiteness_threshold: float = 0.35
    dark_glass_threshold: float = 0.40
    specular_glare_threshold: float = 0.20
    phone_aspect_min: float = 1.35
    phone_aspect_max: float = 2.65
    phone_bezel_regularity_min: float = 0.68
    text_density_min: float = 0.18
