"""
ai_engine: Core AI Engine for Exam Hall Video Analytics.

Provides clean aliases for stages with numeric folder names:
  - preprocessing      -> 01_preprocessing
  - motion_detection   -> 02_motion_detection
  - motion_estimation  -> 03_motion_estimation
  - roi_generation     -> 04_roi_generation
  - rf_detr            -> 05_rf_detr
"""

import importlib
import sys
from pathlib import Path

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# Dynamically bind clean module aliases
preprocessing = importlib.import_module("ai_engine.01_preprocessing")
motion_detection = importlib.import_module("ai_engine.02_motion_detection")
motion_estimation = importlib.import_module("ai_engine.03_motion_estimation")
roi_generation = importlib.import_module("ai_engine.04_roi_generation")

# Stage 1 exports
PreprocessingConfig = preprocessing.PreprocessingConfig
FrameExtractor = preprocessing.FrameExtractor
FrameMetadata = preprocessing.FrameMetadata
VideoPreprocessor = preprocessing.VideoPreprocessor

# Stage 2 exports
MotionDetectionConfig = motion_detection.MotionDetectionConfig
MotionDetector = motion_detection.MotionDetector
MotionFrameResult = motion_detection.MotionFrameResult

# Stage 3 exports
MotionEstimationConfig = motion_estimation.MotionEstimationConfig
MotionEstimator = motion_estimation.MotionEstimator
MotionEstimationResult = motion_estimation.MotionEstimationResult
MotionVector = motion_estimation.MotionVector

# Stage 4 exports
ROIGenerationConfig = roi_generation.ROIGenerationConfig
ROIGenerator = roi_generation.ROIGenerator
ROIDefinition = roi_generation.ROIDefinition
FrameROIResult = roi_generation.FrameROIResult

__all__ = [
    # Submodules
    "preprocessing",
    "motion_detection",
    "motion_estimation",
    "roi_generation",
    # Stage 1
    "PreprocessingConfig",
    "FrameExtractor",
    "FrameMetadata",
    "VideoPreprocessor",
    # Stage 2
    "MotionDetectionConfig",
    "MotionDetector",
    "MotionFrameResult",
    # Stage 3
    "MotionEstimationConfig",
    "MotionEstimator",
    "MotionEstimationResult",
    "MotionVector",
    # Stage 4
    "ROIGenerationConfig",
    "ROIGenerator",
    "ROIDefinition",
    "FrameROIResult",
]
