"""
Pipeline Execution Runner (Stages 1 through 4).
Runs offline CCTV video through Preprocessing, Motion Detection, Motion Estimation, and ROI Generation.

Usage:
  python run_pipeline.py --video media/uploads/your_video.mp4
  python run_pipeline.py --video path/to/video.mp4 --fps 2.0 --visualize
"""

import os
import sys
import subprocess
from pathlib import Path

# Resolve project root whether script is located at root or in ai_engine/
_current = Path(__file__).resolve().parent
if _current.name == "ai_engine":
    PROJECT_ROOT = _current.parent
else:
    PROJECT_ROOT = _current

# Auto-relaunch with .venv python if cv2 or numpy is not in current system python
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
        print("[ERROR] OpenCV ('cv2') is missing in the current Python environment.")
        print(f"Active Python: {sys.executable}")
        print("Please activate the virtual environment: .venv\\Scripts\\activate")
        sys.exit(1)

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import argparse
import json
import logging
import time
from typing import Optional

from ai_engine import (
    MotionDetectionConfig,
    MotionDetector,
    MotionEstimationConfig,
    MotionEstimator,
    PreprocessingConfig,
    ROIGenerationConfig,
    ROIGenerator,
    VideoPreprocessor,
)


def setup_logging(level: int = logging.INFO) -> None:
    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)-7s | %(name)s - %(message)s",
        datefmt="%H:%M:%S",
    )


def parse_args():
    parser = argparse.ArgumentParser(
        description="Run Stages 1-4 of the Exam Hall CCTV Video Analytics Pipeline."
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
        "--motion-method",
        type=str,
        default="MOG2",
        choices=["MOG2", "KNN", "FRAME_DIFF"],
        help="Motion detection method. Default: MOG2.",
    )
    parser.add_argument(
        "--min-motion-area",
        type=int,
        default=350,
        help="Minimum motion region area in pixels. Default: 350.",
    )
    parser.add_argument(
        "--pad-ratio",
        type=float,
        default=0.15,
        help="ROI expansion padding ratio. Default: 0.15 (15%).",
    )
    parser.add_argument(
        "--fallback-full-frame",
        action="store_true",
        help="Fallback to full-frame ROI [0, 0, W, H] when zero motion is detected.",
    )
    parser.add_argument(
        "--visualize",
        action="store_true",
        help="Save annotated images with motion masks and ROI bounding box overlays.",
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
        Path("outputs/test_e2e_pipeline"),
    ]
    for c in candidates:
        if c.exists():
            for ext in [".mp4", ".mkv", ".avi", ".mov"]:
                found = list(c.glob(f"*{ext}"))
                if found:
                    return found[0]
    return None


def resolve_video_path(video_input: str) -> Optional[Path]:
    """Resolve video path checking both relative to CWD and relative to PROJECT_ROOT."""
    p1 = Path(video_input)
    if p1.exists():
        return p1.resolve()

    p2 = PROJECT_ROOT / video_input
    if p2.exists():
        return p2.resolve()

    return None


def run(video_path: Path, args):
    video_id = video_path.stem
    if Path(args.output).is_absolute():
        root_out = Path(args.output)
    else:
        root_out = PROJECT_ROOT / args.output

    start_total_time = time.time()

    print("\n" + "=" * 65)
    print(f"EXAM HALL VIDEO ANALYTICS PIPELINE: '{video_path.name}'")
    print("=" * 65)
    print(f"Source Video : {video_path.resolve()}")
    print(f"Sampling FPS : {args.fps}")
    print(f"Output Root  : {root_out.resolve()}")
    print(f"Visualize    : {args.visualize}")
    print("=" * 65 + "\n")

    # -------------------------------------------------------------
    # STAGE 1: Video Preprocessing (Video -> Frames + Metadata)
    # -------------------------------------------------------------
    print("[1/4] STAGE 1: Extracting Frames & Building Metadata...")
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
        f"      [OK] Extracted {len(frames)} frames @ {s1_summary.get('extracted_fps', args.fps):.2f} FPS "
        f"({s1_summary.get('newly_saved_frames', 0)} new, {s1_summary.get('reused_cached_frames', 0)} cached)."
    )

    # -------------------------------------------------------------
    # STAGE 2: Motion Detection (Frames -> Motion Bounding Boxes)
    # -------------------------------------------------------------
    print("[2/4] STAGE 2: Detecting Motion Regions...")
    s2_out = root_out / "02_motion_detection" / video_id
    m_config = MotionDetectionConfig(
        method=args.motion_method,
        min_region_area=args.min_motion_area,
        save_motion_masks=args.visualize,
        save_annotated_frames=args.visualize,
    )
    detector = MotionDetector(config=m_config)
    motion_results, s2_summary = detector.process_preprocessed_directory(
        input_dir=s1_out,
        output_dir=s2_out,
    )
    print(
        f"      [OK] Found motion in {s2_summary.get('frames_with_motion', 0)}/{len(frames)} frames "
        f"({s2_summary.get('total_motion_regions', 0)} total raw regions)."
    )

    # -------------------------------------------------------------
    # STAGE 3: Motion Estimation (Optical Flow Vectors & Dynamics)
    # -------------------------------------------------------------
    print("[3/4] STAGE 3: Computing Optical Flow & Motion Vectors...")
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
        f"      [OK] Extracted {s3_summary.get('total_motion_vectors_extracted', 0)} motion vectors. "
        f"Validated {s3_summary.get('total_validated_regions', 0)} active motion regions."
    )

    # -------------------------------------------------------------
    # STAGE 4: ROI Generation (Clustered & Padded Candidate ROIs)
    # -------------------------------------------------------------
    print("[4/4] STAGE 4: Generating Clustered & Padded ROIs...")
    s4_out = root_out / "04_roi_generation" / video_id
    r_config = ROIGenerationConfig(
        padding_ratio=args.pad_ratio,
        min_roi_area=1200,
        cluster_distance_threshold=40,
        fallback_to_full_frame=args.fallback_full_frame,
        save_annotated_rois=args.visualize,
    )
    generator = ROIGenerator(config=r_config)
    roi_results, s4_summary = generator.process_pipeline_data(
        preprocessing_dir=s1_out,
        motion_estimation_dir=s3_out,
        output_dir=s4_out,
    )
    print(
        f"      [OK] Generated {s4_summary.get('total_rois_generated', 0)} ROIs "
        f"across {s4_summary.get('frames_with_rois', 0)} active frames."
    )

    elapsed = time.time() - start_total_time

    # -------------------------------------------------------------
    # SUMMARY REPORT
    # -------------------------------------------------------------
    print("\n" + "=" * 65)
    print("PIPELINE EXECUTION SUMMARY")
    print("=" * 65)
    print(f"Total Processing Time : {elapsed:.2f} seconds")
    print(f"Total Video Frames    : {s1_summary.get('total_video_frames', 'N/A')}")
    print(f"Extracted Frames      : {len(frames)}")
    print(f"Frames with Motion    : {s2_summary.get('frames_with_motion', 0)}")
    print(f"Final ROIs Generated  : {s4_summary.get('total_rois_generated', 0)}")
    print("\nGenerated Artifacts:")
    print(f"  * Stage 1 Metadata : {s1_summary.get('metadata_file')}")
    print(f"  * Stage 2 Motion   : {s2_summary.get('output_json')}")
    print(f"  * Stage 3 Flow     : {s3_summary.get('output_json')}")
    print(f"  * Stage 4 ROIs     : {s4_summary.get('output_json')}")
    if args.visualize:
        print(f"  * Annotated ROIs   : {s4_out / 'annotated_rois'}")
    print("=" * 65 + "\n")


def main():
    args = parse_args()
    setup_logging(level=logging.INFO)

    if args.video:
        v_path = resolve_video_path(args.video)
        if not v_path:
            print(f"[ERROR] Video file not found: {args.video}")
            print(f"Checked in: {Path(args.video).resolve()} and {(PROJECT_ROOT / args.video).resolve()}")
            sys.exit(1)
    else:
        v_path = find_default_video()
        if not v_path:
            print("[ERROR] No video specified and no sample found in media/uploads/.")
            print("Usage: python run_pipeline.py --video media/uploads/your_video.mp4")
            sys.exit(1)
        print(f"[INFO] No --video argument provided. Using found sample: {v_path}")

    run(v_path, args)


if __name__ == "__main__":
    main()
