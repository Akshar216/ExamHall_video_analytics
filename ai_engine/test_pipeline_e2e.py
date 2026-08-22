"""
End-to-End Pipeline Integration Test (Stages 1 through 4).
Executes recorded video through:
  Stage 1: 01_preprocessing (Video -> frames + metadata)
  Stage 2: 02_motion_detection (Frames -> motion regions)
  Stage 3: 03_motion_estimation (Frames + motion -> optical flow dynamics)
  Stage 4: 04_roi_generation (Motion info -> clustered & padded ROIs)
"""

import importlib
import json
import shutil
import sys
from pathlib import Path

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import cv2
import numpy as np

# Stage 1
s1_cfg = importlib.import_module("ai_engine.01_preprocessing.config")
s1_mod = importlib.import_module("ai_engine.01_preprocessing.video_preprocessor")
PreprocessingConfig = s1_cfg.PreprocessingConfig
VideoPreprocessor = s1_mod.VideoPreprocessor

# Stage 2
s2_cfg = importlib.import_module("ai_engine.02_motion_detection.config")
s2_mod = importlib.import_module("ai_engine.02_motion_detection.motion_detector")
MotionDetectionConfig = s2_cfg.MotionDetectionConfig
MotionDetector = s2_mod.MotionDetector

# Stage 3
s3_cfg = importlib.import_module("ai_engine.03_motion_estimation.config")
s3_mod = importlib.import_module("ai_engine.03_motion_estimation.motion_estimator")
MotionEstimationConfig = s3_cfg.MotionEstimationConfig
MotionEstimator = s3_mod.MotionEstimator

# Stage 4
s4_cfg = importlib.import_module("ai_engine.04_roi_generation.config")
s4_mod = importlib.import_module("ai_engine.04_roi_generation.roi_generator")
ROIGenerationConfig = s4_cfg.ROIGenerationConfig
ROIGenerator = s4_mod.ROIGenerator


def create_mock_cctv_video(output_path: str, fps: float = 30.0, duration: float = 3.0) -> int:
    """Create 90-frame exam CCTV footage with a candidate moving a hand/cheat sheet."""
    w, h = 1280, 720
    total = int(fps * duration)
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    out = cv2.VideoWriter(output_path, fourcc, fps, (w, h))

    for i in range(total):
        # Base classroom background
        frame = np.ones((h, w, 3), dtype=np.uint8) * 160

        # Desk
        cv2.rectangle(frame, (100, 350), (1180, 700), (90, 60, 40), -1)

        # Seated student body (stationary)
        cv2.circle(frame, (400, 220), 70, (200, 180, 160), -1)
        cv2.rectangle(frame, (300, 290), (500, 500), (50, 80, 160), -1)

        # Movement: From frame 30 to 75, right arm moves forward toward the desk
        if 30 <= i <= 75:
            shift = int((i - 30) * 4)
            # Moving hand/chit
            cv2.rectangle(frame, (480 + shift, 360 + int(shift * 0.3)), (540 + shift, 410 + int(shift * 0.3)), (240, 240, 240), -1)

        cv2.putText(
            frame,
            f"EXAM ROOM 4 | Frame {i} | Time {i/fps:.2f}s",
            (40, 50),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.9,
            (20, 20, 20),
            2,
        )
        out.write(frame)

    out.release()
    return total


def run_e2e_pipeline():
    print("=" * 60)
    print("RUNNING END-TO-END PIPELINE (STAGES 1 TO 4)")
    print("=" * 60)

    work_dir = Path("outputs/test_e2e_pipeline")
    if work_dir.exists():
        shutil.rmtree(work_dir)
    work_dir.mkdir(parents=True, exist_ok=True)

    raw_video = work_dir / "exam_hall_cctv.mp4"
    create_mock_cctv_video(str(raw_video), fps=30.0, duration=3.0)
    print(f"\n[RAW INPUT] Video generated: {raw_video}")

    # -------------------------------------------------------------
    # STAGE 1: 01_preprocessing
    # -------------------------------------------------------------
    print("\n--- [STAGE 1] Executing 01_preprocessing (Video -> Frames) ---")
    s1_output = work_dir / "01_preprocessing"
    p_config = PreprocessingConfig(target_fps=5.0, jpeg_quality=95)
    preprocessor = VideoPreprocessor(config=p_config)
    frames, s1_summary = preprocessor.process_video(
        video_path=raw_video,
        output_dir=s1_output,
        video_id="exam_hall_cctv",
    )
    print(f"  -> Extracted {len(frames)} frames @ 5.0 FPS.")
    assert len(frames) == 15
    assert (s1_output / "frame_metadata.json").exists()

    # -------------------------------------------------------------
    # STAGE 2: 02_motion_detection
    # -------------------------------------------------------------
    print("\n--- [STAGE 2] Executing 02_motion_detection (Frames -> Motion Boxes) ---")
    s2_output = work_dir / "02_motion_detection"
    m_config = MotionDetectionConfig(method="MOG2", min_region_area=250)
    detector = MotionDetector(config=m_config)
    motion_results, s2_summary = detector.process_preprocessed_directory(
        input_dir=s1_output,
        output_dir=s2_output,
    )
    print(f"  -> Detected motion in {s2_summary['frames_with_motion']} frames. Total regions: {s2_summary['total_motion_regions']}.")
    assert (s2_output / "motion_detection.json").exists()

    # -------------------------------------------------------------
    # STAGE 3: 03_motion_estimation
    # -------------------------------------------------------------
    print("\n--- [STAGE 3] Executing 03_motion_estimation (Optical Flow Dynamics) ---")
    s3_output = work_dir / "03_motion_estimation"
    e_config = MotionEstimationConfig(method="DIS", min_magnitude_threshold=0.5)
    estimator = MotionEstimator(config=e_config)
    est_results, s3_summary = estimator.process_sequence(
        preprocessing_dir=s1_output,
        motion_detection_dir=s2_output,
        output_dir=s3_output,
    )
    print(f"  -> Validated {s3_summary['total_validated_regions']} regions, extracted {s3_summary['total_motion_vectors_extracted']} vectors.")
    assert (s3_output / "motion_estimation.json").exists()

    # -------------------------------------------------------------
    # STAGE 4: 04_roi_generation
    # -------------------------------------------------------------
    print("\n--- [STAGE 4] Executing 04_roi_generation (Clustered & Padded ROIs) ---")
    s4_output = work_dir / "04_roi_generation"
    r_config = ROIGenerationConfig(
        padding_ratio=0.15,
        min_roi_area=1200,
        cluster_distance_threshold=40,
        save_annotated_rois=True,
    )
    generator = ROIGenerator(config=r_config)
    roi_results, s4_summary = generator.process_pipeline_data(
        preprocessing_dir=s1_output,
        motion_estimation_dir=s3_output,
        output_dir=s4_output,
    )
    print(f"  -> Generated {s4_summary['total_rois_generated']} ROIs across {s4_summary['frames_with_rois']} active frames.")
    assert (s4_output / "roi_generation.json").exists()

    # Verify ROI format and coordinate clamping
    with open(s4_output / "roi_generation.json", "r", encoding="utf-8") as f:
        final_rois = json.load(f)

    for item in final_rois:
        for r in item["rois"]:
            bx = r["bbox"]
            assert 0 <= bx[0] < bx[2] <= 1280
            assert 0 <= bx[1] < bx[3] <= 720
            assert (bx[2] - bx[0]) * (bx[3] - bx[1]) == r["area"]

    print("\n" + "=" * 60)
    print("SUCCESS: COMPLETE END-TO-END PIPELINE (1 -> 4) FULLY VERIFIED!")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    run_e2e_pipeline()
