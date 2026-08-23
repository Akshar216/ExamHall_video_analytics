"""
CLI entrypoint and batch execution pipeline for 02_motion_detection stage.
"""

import argparse
import logging
import sys
from pathlib import Path
from typing import Optional

try:
    from .config import MotionDetectionConfig
    from .motion_detector import MotionDetector
except (ImportError, ValueError):
    current_dir = Path(__file__).resolve().parent
    if str(current_dir) not in sys.path:
        sys.path.insert(0, str(current_dir))
    from config import MotionDetectionConfig
    from motion_detector import MotionDetector

logger = logging.getLogger("02_motion_detection.pipeline")


def setup_logging(level: int = logging.INFO) -> None:
    """Setup standard console logging format."""
    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)-7s | %(name)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )


def parse_args():
    parser = argparse.ArgumentParser(
        description="02_motion_detection: Detect motion regions from preprocessed video frames."
    )
    parser.add_argument(
        "--input-dir",
        type=str,
        required=True,
        help="Path to 01_preprocessing output directory containing frame_metadata.json.",
    )
    parser.add_argument(
        "--output",
        type=str,
        default=None,
        help="Output directory for motion detection results (defaults to outputs/02_motion_detection/<video_id>).",
    )
    parser.add_argument(
        "--method",
        type=str,
        default="MOG2",
        choices=["MOG2", "KNN", "FRAME_DIFF"],
        help="Background subtraction method (default: MOG2).",
    )
    parser.add_argument(
        "--min-area",
        type=int,
        default=400,
        help="Minimum motion region contour area in pixels (default: 400).",
    )
    parser.add_argument(
        "--save-masks",
        action="store_true",
        help="Save binary motion masks for visual inspection.",
    )
    parser.add_argument(
        "--save-annotated",
        action="store_true",
        help="Save annotated frames with green motion bounding boxes.",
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

    config = MotionDetectionConfig(
        method=args.method,
        min_region_area=args.min_area,
        save_motion_masks=args.save_masks,
        save_annotated_frames=args.save_annotated,
    )

    detector = MotionDetector(config=config)
    results, summary = detector.process_preprocessed_directory(
        input_dir=args.input_dir,
        output_dir=args.output,
    )

    print("\n" + "=" * 55)
    print(f"[SUCCESS] Motion Detection completed for '{summary.get('video_id')}'.")
    print(f"Total Frames Processed : {summary.get('total_frames_processed')}")
    print(f"Frames with Motion     : {summary.get('frames_with_motion')}")
    print(f"Total Motion Regions   : {summary.get('total_motion_regions')}")
    print(f"Output JSON            : {summary.get('output_json')}")
    print("=" * 55 + "\n")


if __name__ == "__main__":
    main()
