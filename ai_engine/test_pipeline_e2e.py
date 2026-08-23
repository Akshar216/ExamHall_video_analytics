"""
End-to-End Pipeline Integration Test (Stages 1 through 8).
Executes recorded video through:
  Stage 1: 01_preprocessing (Video -> frames + metadata)
  Stage 2: 02_motion_detection (Frames -> motion regions)
  Stage 3: 03_motion_estimation (Frames + motion -> optical flow dynamics)
  Stage 4: 04_roi_generation (Motion info -> clustered & padded ROIs)
  Stage 5: 05_rf_detr (RF-DETR Epoch 44 Object Detection)
  Stage 6: 06_sam2 (SAM 2 Instance Segmentation & Pixel Verification: Chit vs Phone)
  Stage 7: 07_event_intelliigence (Temporal Cheating Tracking & Risk Scoring)
  Stage 8: 08_segmentation (Visual Analytics HUD & Video Compilation)
"""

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

from ai_engine import (
    EventIntelligenceConfig,
    MotionDetectionConfig,
    MotionDetector,
    MotionEstimationConfig,
    MotionEstimator,
    PreprocessingConfig,
    RFDetrConfig,
    RFDetrDetector,
    ROIGenerationConfig,
    ROIGenerator,
    SAM2Config,
    SAM2Segmenter,
    SegmentationConfig,
    VideoPreprocessor,
    run_event_intelligence_stage,
    run_sam2_stage,
    run_segmentation_stage,
)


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
            # Moving hand/chit (white paper)
            cv2.rectangle(
                frame,
                (480 + shift, 360 + int(shift * 0.3)),
                (540 + shift, 410 + int(shift * 0.3)),
                (240, 240, 240),
                -1,
            )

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
    print("=" * 70)
    print("RUNNING END-TO-END PIPELINE INTEGRATION TEST (STAGES 1 TO 8)")
    print("=" * 70)

    work_dir = PROJECT_ROOT / "outputs" / "test_e2e_pipeline"
    if work_dir.exists():
        shutil.rmtree(work_dir)
    work_dir.mkdir(parents=True, exist_ok=True)

    raw_video = work_dir / "exam_hall_cctv.mp4"
    create_mock_cctv_video(str(raw_video), fps=30.0, duration=3.0)
    print(f"\n[RAW INPUT] Video generated: {raw_video}")

    video_id = "exam_hall_cctv"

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
        video_id=video_id,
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
    print(f"  -> Detected motion in {s2_summary['frames_with_motion']} frames.")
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

    # -------------------------------------------------------------
    # STAGE 5: 05_rf_detr
    # -------------------------------------------------------------
    print("\n--- [STAGE 5] Executing 05_rf_detr (RF-DETR Object Detection) ---")
    s5_output = work_dir / "05_rf_detr"
    rf_config = RFDetrConfig(confidence_threshold=0.15, use_rois=True)
    rf_detector = RFDetrDetector(config=rf_config, project_root=PROJECT_ROOT)
    detr_results, s5_summary = rf_detector.process_sequence(
        preprocessing_dir=s1_output,
        roi_dir=s4_output,
        output_dir=s5_output,
        video_id=video_id,
    )
    print(f"  -> Completed RF-DETR detection on {len(detr_results)} frames.")
    assert (s5_output / "detections.json").exists()

    # -------------------------------------------------------------
    # STAGE 6: 06_sam2 (Pixel Verification & Chit-to-Phone Correction)
    # -------------------------------------------------------------
    print("\n--- [STAGE 6] Executing 06_sam2 (Instance Segmentation & Pixel Cross-Verification) ---")
    s6_output = work_dir / "06_sam2"
    sam2_cfg = SAM2Config(save_annotated_masks=True)
    sam2_results, s6_summary = run_sam2_stage(
        preprocessing_dir=s1_output,
        detr_dir=s5_output,
        output_dir=s6_output,
        video_id=video_id,
        config=sam2_cfg,
    )
    print(f"  -> SAM 2 verified {len(sam2_results)} frames ({s6_summary['total_reclassifications']} reclassifications).")
    assert (s6_output / "sam2_segmentation.json").exists()

    # Test standalone SAM 2 Pixel Cross-Verification logic explicitly:
    # 1) Dark glass rectangle -> Should be verified as PHONE even if DETR said CHIT
    sam_engine = SAM2Segmenter(config=sam2_cfg)
    test_img_phone = np.zeros((200, 200, 3), dtype=np.uint8)
    # Dark glass phone screen (V ~ 20, S ~ 10, aspect ratio ~ 2.0)
    cv2.rectangle(test_img_phone, (50, 20), (110, 140), (25, 25, 25), -1)
    ver_phone = sam_engine.verify_pixels(
        image_bgr=test_img_phone,
        bbox=[50, 20, 110, 140],
        detr_class_name="chit",
        detr_confidence=0.60,
    )
    print(f"  -> Test Case 1 (Dark Glass & Phone Aspect): Reclassified={ver_phone.is_reclassified}, Final={ver_phone.verified_class}")
    assert ver_phone.verified_class == "phone", f"Expected phone, got {ver_phone.verified_class}"

    # 2) White diffuse paper with text strokes -> Should be verified as CHIT
    test_img_chit = np.ones((200, 200, 3), dtype=np.uint8) * 120
    # White paper sheet (V ~ 240, S ~ 5) with dark pen marks
    cv2.rectangle(test_img_chit, (40, 40), (120, 100), (245, 245, 245), -1)
    cv2.putText(test_img_chit, "FORMULAS", (45, 70), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (10, 10, 10), 1)
    ver_chit = sam_engine.verify_pixels(
        image_bgr=test_img_chit,
        bbox=[40, 40, 120, 100],
        detr_class_name="chit",
        detr_confidence=0.75,
    )
    print(f"  -> Test Case 2 (White Paper Sheet): Reclassified={ver_chit.is_reclassified}, Final={ver_chit.verified_class}")
    assert ver_chit.verified_class == "chit", f"Expected chit, got {ver_chit.verified_class}"

    # -------------------------------------------------------------
    # STAGE 7: 07_event_intelliigence
    # -------------------------------------------------------------
    print("\n--- [STAGE 7] Executing 07_event_intelligence (Temporal Cheating Events & Risk) ---")
    s7_output = work_dir / "07_event_intelligence"
    event_cfg = EventIntelligenceConfig()
    incidents, s7_summary = run_event_intelligence_stage(
        sam2_dir=s6_output,
        output_dir=s7_output,
        video_id=video_id,
        motion_estimation_dir=s3_output,
        config=event_cfg,
    )
    print(f"  -> Formulated {s7_summary['total_incidents_detected']} incidents. Hall Risk: {s7_summary['overall_hall_integrity_risk_score']}.")
    assert (s7_output / "event_intelligence.json").exists()

    # -------------------------------------------------------------
    # STAGE 8: 08_segmentation
    # -------------------------------------------------------------
    print("\n--- [STAGE 8] Executing 08_segmentation (Visual Analytics & Video) ---")
    s8_output = work_dir / "08_segmentation"
    seg_cfg = SegmentationConfig(export_composite_video=True, output_video_fps=5.0)
    rendered_frames, s8_summary = run_segmentation_stage(
        preprocessing_dir=s1_output,
        output_dir=s8_output,
        video_id=video_id,
        roi_dir=s4_output,
        motion_dir=s3_output,
        sam2_dir=s6_output,
        event_dir=s7_output,
        config=seg_cfg,
    )
    print(f"  -> Generated {len(rendered_frames)} visual analytics frames.")
    assert (s8_output / "segmentation_summary.json").exists()
    assert (s8_output / f"{video_id}_visual_analytics.mp4").exists()

    print("\n" + "=" * 70)
    print("SUCCESS: ALL 8 STAGES OF THE PIPELINE VERIFIED AND FULLY OPERATIONAL!")
    print("=" * 70 + "\n")


if __name__ == "__main__":
    run_e2e_pipeline()
