"""
01_preprocessing: Video preprocessing and frame extraction module for CCTV exam feeds.
"""

from .config import PreprocessingConfig
from .frame_extractor import FrameExtractor, FrameMetadata
from .video_preprocessor import VideoPreprocessor

__all__ = [
    "PreprocessingConfig",
    "FrameExtractor",
    "FrameMetadata",
    "VideoPreprocessor",
]
