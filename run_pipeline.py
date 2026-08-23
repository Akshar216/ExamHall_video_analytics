"""
Master Pipeline Execution Runner (Stages 1 through 8).
Executes the full Exam Hall CCTV Video Analytics Pipeline:
  - Stage 1: 01_preprocessing (Video -> Frames + Metadata)
  - Stage 2: 02_motion_detection (Frames -> Motion Bounding Boxes)
  - Stage 3: 03_motion_estimation (Frames + Motion -> Optical Flow Vectors)
  - Stage 4: 04_roi_generation (Motion Info -> Clustered Candidate ROIs)
  - Stage 5: 05_rf_detr (RF-DETR Epoch 44 Object Detection)
  - Stage 6: 06_sam2 (SAM 2 Instance Segmentation & Pixel-by-Pixel Verification: Chit vs Phone)
  - Stage 7: 07_event_intelliigence (Temporal Cheating Events Tracking & Risk Scoring)
  - Stage 8: 08_segmentation (Unified Visual Analytics Overlays, Composite Video & Interactive Dashboard)

Usage:
  python run_pipeline.py --video media/uploads/test_1.mkv --fps 2.0 --visualize
  python run_pipeline.py --video media/uploads/test_1.mkv --threshold 0.20 --use-rois
"""

import sys
from pathlib import Path

# Add project root and my_project to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
my_project_dir = PROJECT_ROOT / "my_project"
if str(my_project_dir) not in sys.path:
    sys.path.insert(0, str(my_project_dir))

try:
    from ai_engine.run_pipeline import main
except ImportError:
    from my_project.ai_engine.run_pipeline import main

if __name__ == "__main__":
    main()

