"""
CLI entrypoint and batch execution pipeline for 03_motion_estimation stage.
"""

import argparse
import logging
import sys
from pathlib import Path

try:
    from .config import MotionEstimationConfig
    from .motion_estimator import MotionEstimator
except (ImportError, ValueError):
    current_dir = Path(__file__).resolve().parent
    if str(current_dir) not in sys.path:
        sys.path.insert(0, str(current_dir))
    from config import MotionEstimationConfig
    from motion_estimator import MotionEstimator

logger = logging.getLogger("03_motion_estimation.pipeline")


def setup_logging(level: int = logging.INFO) -> None:
    """Setup standard console logging format."""
    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)-7s | %(name)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )


def parse_args():
    parser = argparse.ArgumentParser(
        description="03_motion_estimation: Estimate optical flow motion vectors and dynamics."
    )
    parser.add_argument(
        "--prep-dir",
        type=str,
        required=True,
        help="Path to 01_preprocessing output directory containing frame_metadata.json.",
    )
    parser.add_argument(
        "--motion-dir",
        type=str,
        required=True,
        help="Path to 02_motion_detection output directory containing motion_detection.json.",
    )
    parser.add_argument(
        "--output",
        type=str,
        default=None,
        help="Output directory for motion estimation results.",
    )
    parser.add_argument(
        "--method",
        type=str,
        default="DIS",
        choices=["DIS", "FARNEBACK"],
        help="Optical flow estimation algorithm (default: DIS).",
    )
    parser.add_argument(
        "--min-magnitude",
        type=float,
        default=0.8,
        help="Minimum motion velocity magnitude threshold (pixels/frame).",
    )
    parser.add_argument(
        "--grid-step",
        type=int,
        default=16,
        help="Pixel step for sampling motion vector grid points (default: 16).",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Enable debug logging.",
    )
    return parser.parse_args()


def main():
    args = parse_args()
    log_level = logging.DEBUG if args.verbose else logging.INFO
    setup_logging(level=log_level)

    config = MotionEstimationConfig(
        method=args.method,
        min_magnitude_threshold=args.min_magnitude,
        vector_grid_step=args.grid_step,
    )

    estimator = MotionEstimator(config=config)
    results, summary = estimator.process_sequence(
        preprocessing_dir=args.prep_dir,
        motion_detection_dir=args.motion_dir,
        output_dir=args.output,
    )

    print("\n" + "=" * 55)
    print(f"[SUCCESS] Motion Estimation completed for '{summary.get('video_id')}'.")
    print(f"Total Frames Processed   : {summary.get('total_frames_processed')}")
    print(f"Validated Motion Regions : {summary.get('total_validated_regions')}")
    print(f"Motion Vectors Extracted : {summary.get('total_motion_vectors_extracted')}")
    print(f"Output JSON              : {summary.get('output_json')}")
    print("=" * 55 + "\n")


if __name__ == "__main__":
    main()
