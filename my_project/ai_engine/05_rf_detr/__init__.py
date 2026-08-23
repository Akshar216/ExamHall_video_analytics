"""
05_rf_detr: RF-DETR object detection and suspicious item identification stage.
"""

from .config import RFDetrConfig
from .detector import CLASS_COLORS, CLASS_NAMES, RFDetrDetector

__all__ = [
    "RFDetrConfig",
    "RFDetrDetector",
    "CLASS_NAMES",
    "CLASS_COLORS",
]
