"""
ai_engine: Core AI Engine for Exam Hall Video Analytics (Stages 1 through 8).

Provides clean aliases and unified exports for all 8 modular stages:
  - preprocessing        -> 01_preprocessing
  - motion_detection     -> 02_motion_detection
  - motion_estimation    -> 03_motion_estimation
  - roi_generation       -> 04_roi_generation
  - rf_detr              -> 05_rf_detr
  - sam2                 -> 06_sam2
  - event_intelligence   -> 07_event_intelliigence
  - segmentation         -> 08_segmentation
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
rf_detr = importlib.import_module("ai_engine.05_rf_detr")
sam2 = importlib.import_module("ai_engine.06_sam2")
event_intelligence = importlib.import_module("ai_engine.07_event_intelliigence")
segmentation = importlib.import_module("ai_engine.08_segmentation")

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

# Stage 5 exports
RFDetrConfig = rf_detr.RFDetrConfig
RFDetrDetector = rf_detr.RFDetrDetector
CLASS_NAMES = rf_detr.CLASS_NAMES
CLASS_COLORS = rf_detr.CLASS_COLORS

# Stage 6 exports
SAM2Config = sam2.SAM2Config
SAM2Segmenter = sam2.SAM2Segmenter
PixelVerificationResult = sam2.PixelVerificationResult
run_sam2_stage = sam2.run_sam2_stage

# Stage 7 exports
EventIntelligenceConfig = event_intelligence.EventIntelligenceConfig
EventAnalyzer = event_analyzer = event_intelligence.EventAnalyzer
CheatingIncident = event_intelligence.CheatingIncident
run_event_intelligence_stage = event_intelligence.run_event_intelligence_stage

# Stage 8 exports
SegmentationConfig = segmentation.SegmentationConfig
SceneSegmenter = segmentation.SceneSegmenter
run_segmentation_stage = segmentation.run_segmentation_stage

__all__ = [
    # Submodules
    "preprocessing",
    "motion_detection",
    "motion_estimation",
    "roi_generation",
    "rf_detr",
    "sam2",
    "event_intelligence",
    "segmentation",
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
    # Stage 5
    "RFDetrConfig",
    "RFDetrDetector",
    "CLASS_NAMES",
    "CLASS_COLORS",
    # Stage 6
    "SAM2Config",
    "SAM2Segmenter",
    "PixelVerificationResult",
    "run_sam2_stage",
    # Stage 7
    "EventIntelligenceConfig",
    "EventAnalyzer",
    "CheatingIncident",
    "run_event_intelligence_stage",
    # Stage 8
    "SegmentationConfig",
    "SceneSegmenter",
    "run_segmentation_stage",
]
