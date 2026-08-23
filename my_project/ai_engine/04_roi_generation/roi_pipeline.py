"""
CLI entrypoint and execution pipeline for 04_roi_generation stage.
"""

import argparse
import logging
import sys
from pathlib import Path

try:
    from .config import ROIGenerationConfig
    from .roi_generator import ROIGenerator
except (ImportError, ValueError):
    current_dir = Path(__file__).resolve().parent
    if str(current_dir) not in sys.path:
        sys.path.insert(0, str(current_dir))
    from config import ROIGenerationConfig
    from roi_generator import ROIGenerator

logger = logging.getLogger("04_roi_generation.pipeline")


def setup_logging(level: int = logging.INFO) -> None:
    """Setup standard console logging format."""
    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)-7s | %(name)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )


def parse_args():
    parser = argparse.ArgumentParser(
        description="04_roi_generation: Generate expanded, clustered Regions of Interest (ROI) for RF-DETR."
    )
    parser.add_argument(
        "--prep-dir",
        type=str,
        required=True,
        help="Path to 01_preprocessing output directory containing frame_metadata.json.",
    )
    parser.add_argument(
        "--est-dir",
        type=str,
        default=None,
        help="Path to 03_motion_estimation output directory containing motion_estimation.json.",
    )
    parser.add_argument(
        "--motion-dir",
        type=str,
        default=None,
        help="Path to 02_motion_detection output directory containing motion_detection.json (fallback).",
    )
    parser.add_argument(
        "--output",
        type=str,
        default=None,
        help="Output destination directory for roi_generation.json.",
    )
    parser.add_argument(
        "--pad-ratio",
        type=float,
        default=0.15,
        help="Proportional expansion padding ratio (default: 0.15 = 15%).",
    )
    parser.add_argument(
        "--min-area",
        type=int,
        default=1200,
        help="Minimum pixel area for an ROI (default: 1200).",
    )
    parser.add_argument(
        "--cluster-dist",
        type=float,
        default=40.0,
        help="Pixel distance threshold to merge nearby motion clusters (default: 40.0).",
    )
    parser.add_argument(
        "--fallback",
        action="store_true",
        help="Fallback to a full-frame ROI [0, 0, W, H] when no motion is detected.",
    )
    parser.add_argument(
        "--save-annotated",
        action="store_true",
        help="Save annotated images with blue ROI bounding box overlays.",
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

    config = ROIGenerationConfig(
        padding_ratio=args.pad_ratio,
        min_roi_area=args.min_area,
        cluster_distance_threshold=args.cluster_dist,
        fallback_to_full_frame=args.fallback,
        save_annotated_rois=args.save_annotated,
    )

    generator = ROIGenerator(config=config)
    results, summary = generator.process_pipeline_data(
        preprocessing_dir=args.prep_dir,
        motion_estimation_dir=args.est_dir,
        motion_detection_dir=args.motion_dir,
        output_dir=args.output,
    )

    print("\n" + "=" * 55)
    print(f"[SUCCESS] ROI Generation completed for '{summary.get('video_id')}'.")
    print(f"Total Frames Processed : {summary.get('total_frames_processed')}")
    print(f"Frames with ROIs       : {summary.get('frames_with_rois')}")
    print(f"Total ROIs Generated   : {summary.get('total_rois_generated')}")
    print(f"Output JSON            : {summary.get('output_json')}")
    print("=" * 55 + "\n")


if __name__ == "__main__":
    main()
