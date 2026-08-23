"""
06_sam2: SAM 2 Instance Segmentation and Pixel-by-Pixel Cross-Verification Stage.
"""

from .config import SAM2Config
from .sam2_pipeline import run_sam2_stage
from .sam2_segmenter import PixelVerificationResult, SAM2Segmenter

__all__ = [
    "SAM2Config",
    "SAM2Segmenter",
    "PixelVerificationResult",
    "run_sam2_stage",
]
