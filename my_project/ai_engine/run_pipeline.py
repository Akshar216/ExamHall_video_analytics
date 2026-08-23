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

import argparse
import json
import logging
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Optional

# Resolve project root
_current = Path(__file__).resolve().parent
if _current.name == "ai_engine":
    PROJECT_ROOT = _current.parent
else:
    PROJECT_ROOT = _current

# Auto-relaunch with .venv python if cv2 or torch is missing
try:
    import cv2
    import numpy
except ImportError:
    venv_candidates = [
        PROJECT_ROOT / ".venv" / "Scripts" / "python.exe",
        PROJECT_ROOT / "venv" / "Scripts" / "python.exe",
        PROJECT_ROOT / ".venv" / "bin" / "python",
        PROJECT_ROOT / "venv" / "bin" / "python",
    ]
    venv_py = next((p for p in venv_candidates if p.exists()), None)
    if venv_py and Path(sys.executable).resolve() != venv_py.resolve():
        cmd = [str(venv_py)] + sys.argv
        sys.exit(subprocess.run(cmd).returncode)
    else:
        print("[ERROR] Required dependencies missing in active Python environment.")
        sys.exit(1)

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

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
    SegmentationConfig,
    VideoPreprocessor,
    run_event_intelligence_stage,
    run_sam2_stage,
    run_segmentation_stage,
)
from ai_engine.visual_dashboard import generate_html_dashboard


def setup_logging(level: int = logging.INFO) -> None:
    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)-7s | %(name)s - %(message)s",
        datefmt="%H:%M:%S",
    )


def parse_args():
    parser = argparse.ArgumentParser(
        description="Run Stages 1-8 of the Exam Hall CCTV Video Analytics Pipeline."
    )
    parser.add_argument(
        "--video",
        type=str,
        default=None,
        help="Path to the CCTV video file (.mp4, .mkv, .avi). If omitted, searches media/uploads/.",
    )
    parser.add_argument(
        "--fps",
        type=float,
        default=2.0,
        help="Target frame extraction rate (FPS). Default: 2.0.",
    )
    parser.add_argument(
        "--output",
        type=str,
        default="outputs",
        help="Root directory for stage outputs. Default: outputs/.",
    )
    parser.add_argument(
        "--threshold",
        type=float,
        default=0.20,
        help="Detection confidence threshold for RF-DETR. Default: 0.20.",
    )
    parser.add_argument(
        "--checkpoint",
        type=str,
        default=None,
        help="Custom path to fine-tuned RF-DETR weights (defaults to best Epoch 44 checkpoint).",
    )
    parser.add_argument(
        "--device",
        type=str,
        default="auto",
        help="Inference device: 'cuda', 'cpu', or 'auto'.",
    )
    parser.add_argument(
        "--use-rois",
        action="store_true",
        default=True,
        help="Enable Stage 4 ROI-guided localized RF-DETR detection.",
    )
    parser.add_argument(
        "--visualize",
        action="store_true",
        default=True,
        help="Save annotated images, segmentation masks, and composite video.",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Force re-extraction of frames instead of resuming from cache.",
    )
    return parser.parse_args()


def find_default_video() -> Optional[Path]:
    """Look for video files in media/uploads/ or outputs/."""
    candidates = [
        PROJECT_ROOT / "media" / "uploads",
        Path("media/uploads"),
        PROJECT_ROOT / "outputs" / "test_e2e_pipeline",
    ]
    for c in candidates:
        if c.exists():
            for ext in [".mkv", ".mp4", ".avi", ".mov"]:
                found = sorted(list(c.glob(f"*{ext}")), key=lambda x: x.stat().st_size)
                if found:
                    return found[0]
    return None


def resolve_video_path(video_input: str) -> Optional[Path]:
    p1 = Path(video_input)
    if p1.exists():
        return p1.resolve()

    p2 = PROJECT_ROOT / video_input
    if p2.exists():
        return p2.resolve()

    return None


def run_pipeline(video_path: Path, args):
    video_id = video_path.stem
    if Path(args.output).is_absolute():
        root_out = Path(args.output)
    else:
        root_out = PROJECT_ROOT / args.output

    start_total_time = time.time()

    print("\n" + "=" * 70)
    print(f"EXAM HALL VIDEO ANALYTICS: FULL END-TO-END PIPELINE (STAGES 1 - 8)")
    print("=" * 70)
    print(f"Source Video : {video_path.resolve()}")
    print(f"Sampling FPS : {args.fps}")
    print(f"Threshold    : {args.threshold}")
    print(f"Output Root  : {root_out.resolve()}")
    print(f"Device       : {args.device.upper()}")
    print("=" * 70 + "\n")

    # -------------------------------------------------------------
    # STAGE 1: Video Preprocessing (Video -> Frames + Metadata)
    # -------------------------------------------------------------
    print("[1/8] STAGE 1: Extracting Frames & Building Metadata...")
    s1_out = root_out / "01_preprocessing" / video_id
    p_config = PreprocessingConfig(
        target_fps=args.fps if args.fps > 0 else None,
        jpeg_quality=95,
        resume=not args.overwrite,
        overwrite=args.overwrite,
    )
    preprocessor = VideoPreprocessor(config=p_config)
    frames, s1_summary = preprocessor.process_video(
        video_path=video_path,
        output_dir=s1_out,
        video_id=video_id,
    )
    print(
        f"      [OK] Extracted {len(frames)} frames @ {s1_summary.get('extracted_fps', args.fps):.2f} FPS."
    )

    # -------------------------------------------------------------
    # STAGE 2: Motion Detection (Frames -> Motion Bounding Boxes)
    # -------------------------------------------------------------
    print("[2/8] STAGE 2: Detecting Motion Regions (MOG2)...")
    s2_out = root_out / "02_motion_detection" / video_id
    m_config = MotionDetectionConfig(
        method="MOG2",
        min_region_area=350,
        save_motion_masks=args.visualize,
        save_annotated_frames=args.visualize,
    )
    detector = MotionDetector(config=m_config)
    motion_results, s2_summary = detector.process_preprocessed_directory(
        input_dir=s1_out,
        output_dir=s2_out,
    )
    print(
        f"      [OK] Found motion in {s2_summary.get('frames_with_motion', 0)}/{len(frames)} frames."
    )

    # -------------------------------------------------------------
    # STAGE 3: Motion Estimation (Optical Flow Vectors & Dynamics)
    # -------------------------------------------------------------
    print("[3/8] STAGE 3: Computing Optical Flow & Motion Vectors (DIS)...")
    s3_out = root_out / "03_motion_estimation" / video_id
    e_config = MotionEstimationConfig(
        method="DIS",
        min_magnitude_threshold=0.8,
        vector_grid_step=16,
    )
    estimator = MotionEstimator(config=e_config)
    est_results, s3_summary = estimator.process_sequence(
        preprocessing_dir=s1_out,
        motion_detection_dir=s2_out,
        output_dir=s3_out,
    )
    print(
        f"      [OK] Extracted {s3_summary.get('total_motion_vectors_extracted', 0)} motion vectors."
    )

    # -------------------------------------------------------------
    # STAGE 4: ROI Generation (Clustered & Padded Candidate ROIs)
    # -------------------------------------------------------------
    print("[4/8] STAGE 4: Generating Clustered & Padded Candidate ROIs...")
    s4_out = root_out / "04_roi_generation" / video_id
    r_config = ROIGenerationConfig(
        padding_ratio=0.15,
        min_roi_area=1200,
        cluster_distance_threshold=40,
        fallback_to_full_frame=True,
        save_annotated_rois=args.visualize,
    )
    generator = ROIGenerator(config=r_config)
    roi_results, s4_summary = generator.process_pipeline_data(
        preprocessing_dir=s1_out,
        motion_estimation_dir=s3_out,
        output_dir=s4_out,
    )
    print(
        f"      [OK] Generated {s4_summary.get('total_rois_generated', 0)} candidate ROIs."
    )

    # -------------------------------------------------------------
    # STAGE 5: RF-DETR Object Detection (Epoch 44 Fine-Tuned Model)
    # -------------------------------------------------------------
    print("[5/8] STAGE 5: Running RF-DETR Object Detection (Epoch 44 Checkpoint)...")
    s5_out = root_out / "05_rf_detr" / video_id
    rf_config = RFDetrConfig(
        checkpoint_path=args.checkpoint,
        confidence_threshold=args.threshold,
        device=args.device,
        use_rois=args.use_rois,
        save_annotated_detections=args.visualize,
    )
    rf_detector = RFDetrDetector(config=rf_config, project_root=PROJECT_ROOT)
    detr_results, s5_summary = rf_detector.process_sequence(
        preprocessing_dir=s1_out,
        roi_dir=s4_out if args.use_rois else None,
        output_dir=s5_out,
        video_id=video_id,
    )
    print(
        f"      [OK] RF-DETR ({s5_summary.get('checkpoint_used')}): Detected {s5_summary.get('total_suspicious_items_detected', 0)} suspicious objects."
    )

    # -------------------------------------------------------------
    # STAGE 6: SAM 2 Instance Segmentation & Pixel-by-Pixel Verification
    # -------------------------------------------------------------
    print("[6/8] STAGE 6: Running SAM 2 Segmentation & Pixel Verification (Chit vs Phone)...")
    s6_out = root_out / "06_sam2" / video_id
    sam2_cfg = SAM2Config(
        device=args.device,
        save_annotated_masks=args.visualize,
    )
    sam2_results, s6_summary = run_sam2_stage(
        preprocessing_dir=s1_out,
        detr_dir=s5_out,
        output_dir=s6_out,
        video_id=video_id,
        config=sam2_cfg,
    )
    print(
        f"      [OK] SAM 2: Completed pixel-by-pixel verification. {s6_summary.get('total_reclassifications', 0)} items cross-verified & reclassified."
    )

    # -------------------------------------------------------------
    # STAGE 7: Event Intelligence (Temporal Cheating Events & Risk Scoring)
    # -------------------------------------------------------------
    print("[7/8] STAGE 7: Synthesizing Temporal Cheating Events & Integrity Risk Score...")
    s7_out = root_out / "07_event_intelliigence" / video_id
    event_cfg = EventIntelligenceConfig()
    incidents, s7_summary = run_event_intelligence_stage(
        sam2_dir=s6_out,
        output_dir=s7_out,
        video_id=video_id,
        motion_estimation_dir=s3_out,
        config=event_cfg,
    )
    print(
        f"      [OK] Event Intelligence: {s7_summary.get('total_incidents_detected', 0)} incidents. "
        f"Hall Status: {s7_summary.get('hall_risk_severity', 'CLEAR')} ({s7_summary.get('overall_hall_integrity_risk_score', 0):.0f}/100 Risk)."
    )

    # -------------------------------------------------------------
    # STAGE 8: Unified Scene Segmentation, Video Analytics & HTML Dashboard
    # -------------------------------------------------------------
    print("[8/8] STAGE 8: Rendering Unified Visual Analytics Video & Interactive Dashboard...")
    s8_out = root_out / "08_segmentation" / video_id
    seg_cfg = SegmentationConfig(
        export_composite_video=True,
        output_video_fps=args.fps if args.fps > 0 else 5.0,
        save_individual_frames=True,
    )
    rendered_frames, s8_summary = run_segmentation_stage(
        preprocessing_dir=s1_out,
        output_dir=s8_out,
        video_id=video_id,
        roi_dir=s4_out,
        motion_dir=s3_out,
        sam2_dir=s6_out,
        event_dir=s7_out,
        config=seg_cfg,
    )

    # Load reclassifications
    reclass_list = []
    reclass_file = s6_out / "reclassifications.json"
    if reclass_file.exists():
        with open(reclass_file, "r", encoding="utf-8") as f:
            reclass_list = json.load(f)

    # Generate standalone interactive HTML dashboard
    dashboard_path = generate_html_dashboard(
        output_dir=root_out / video_id,
        video_id=video_id,
        s1_summary=s1_summary,
        s2_summary=s2_summary,
        s3_summary=s3_summary,
        s4_summary=s4_summary,
        s5_summary=s5_summary,
        s6_summary=s6_summary,
        s7_summary=s7_summary,
        s8_summary=s8_summary,
        incidents=incidents,
        reclassifications=reclass_list,
        sam2_records=sam2_results,
    )
    print(f"      [OK] Composite Video Encoded: {s8_summary.get('composite_video_path')}")
    print(f"      [OK] Interactive Dashboard  : {dashboard_path.resolve()}")

    elapsed = time.time() - start_total_time

    # -------------------------------------------------------------
    # FINAL EXECUTION SUMMARY
    # -------------------------------------------------------------
    print("\n" + "=" * 70)
    print("PIPELINE EXECUTION COMPLETE (STAGES 1 TO 8)")
    print("=" * 70)
    print(f"Total Elapsed Time      : {elapsed:.2f} seconds")
    print(f"Total Video Frames      : {s1_summary.get('total_video_frames', 'N/A')}")
    print(f"Processed Frames        : {len(frames)}")
    print(f"Suspicious DETR Objects : {s5_summary.get('total_suspicious_items_detected', 0)}")
    print(f"SAM 2 Reclassifications : {s6_summary.get('total_reclassifications', 0)}")
    print(f"Cheating Incidents      : {s7_summary.get('total_incidents_detected', 0)}")
    print(f"Overall Hall Risk Score : {s7_summary.get('overall_hall_integrity_risk_score', 0):.0f}/100 ({s7_summary.get('hall_risk_severity', 'CLEAR')})")
    print("\nGenerated Artifacts:")
    print(f"  * Interactive Dashboard : {dashboard_path.resolve()}")
    print(f"  * Visual Analytics Video: {s8_summary.get('composite_video_path')}")
    print(f"  * Event Intelligence   : {s7_summary.get('output_json')}")
    print(f"  * SAM 2 Segmentation   : {s6_summary.get('output_json')}")
    print(f"  * RF-DETR Detections   : {s5_summary.get('output_json')}")
    print("=" * 70 + "\n")

    return {
        "dashboard_path": str(dashboard_path.resolve()),
        "video_path": s8_summary.get("composite_video_path"),
        "incidents_count": s7_summary.get("total_incidents_detected", 0),
        "risk_score": s7_summary.get("overall_hall_integrity_risk_score", 0),
    }


def main():
    args = parse_args()
    setup_logging(level=logging.INFO)

    if args.video:
        v_path = resolve_video_path(args.video)
        if not v_path:
            print(f"[ERROR] Video file not found: {args.video}")
            sys.exit(1)
    else:
        v_path = find_default_video()
        if not v_path:
            print("[ERROR] No video specified and no video found in media/uploads/.")
            sys.exit(1)
        print(f"[INFO] Using found video: {v_path}")

    run_pipeline(v_path, args)


if __name__ == "__main__":
    main()
