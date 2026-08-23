"""
High-level VideoPreprocessor orchestrator and CLI entrypoint for 01_preprocessing stage.
Provides batch video processing, logging configuration, and easy API integration.
"""

import argparse
import logging
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

try:
    from .config import PreprocessingConfig
    from .frame_extractor import FrameExtractor, FrameMetadata
except (ImportError, ValueError):
    # Standalone script execution fallback
    current_dir = Path(__file__).resolve().parent
    if str(current_dir) not in sys.path:
        sys.path.insert(0, str(current_dir))
    from config import PreprocessingConfig
    from frame_extractor import FrameExtractor, FrameMetadata

# Configure module-level logger
logger = logging.getLogger("01_preprocessing")


def setup_logging(level: int = logging.INFO) -> None:
    """Setup standard console logging format."""
    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)-7s | %(name)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )


class VideoPreprocessor:
    """
    Main interface for preprocessing recorded CCTV videos.
    """

    def __init__(self, config: Optional[PreprocessingConfig] = None):
        self.config = config or PreprocessingConfig()
        self.extractor = FrameExtractor(config=self.config)

    def process_video(
        self,
        video_path: Union[str, Path],
        output_dir: Optional[Union[str, Path]] = None,
        video_id: Optional[str] = None,
    ) -> Tuple[List[FrameMetadata], Dict[str, Any]]:
        """
        Process a single offline recorded video file.

        Args:
            video_path: Path to the input video file
            output_dir: Output folder (defaults to <default_output_root>/<video_id>)
            video_id: Optional custom identifier for the video

        Returns:
            Tuple of (List of FrameMetadata, Summary dictionary)
        """
        path_obj = Path(video_path)
        vid_id = video_id or path_obj.stem

        if output_dir is None:
            out_path = Path(self.config.default_output_root) / vid_id
        else:
            out_path = Path(output_dir)

        logger.info(f"Starting preprocessing for video: {path_obj}")
        logger.info(f"Target output directory: {out_path}")

        frames, summary = self.extractor.extract(
            video_path=str(path_obj),
            output_dir=str(out_path),
            video_id=vid_id,
        )

        return frames, summary

    def process_directory(
        self,
        video_dir: Union[str, Path],
        output_root: Optional[Union[str, Path]] = None,
        extensions: Tuple[str, ...] = (".mp4", ".mkv", ".avi", ".mov"),
    ) -> Dict[str, Dict[str, Any]]:
        """
        Process all videos within a directory.

        Args:
            video_dir: Directory containing CCTV video files
            output_root: Root directory for outputs
            extensions: Tuple of supported video file extensions

        Returns:
            Dictionary mapping video_id -> summary dictionary
        """
        dir_obj = Path(video_dir)
        if not dir_obj.is_dir():
            raise NotADirectoryError(f"Directory not found: {video_dir}")

        root_out = Path(output_root or self.config.default_output_root)
        video_files = [
            p for p in dir_obj.iterdir()
            if p.is_file() and p.suffix.lower() in extensions
        ]
        video_files.sort()

        logger.info(f"Found {len(video_files)} video files in {dir_obj}")

        results: Dict[str, Dict[str, Any]] = {}
        for v_path in video_files:
            vid_id = v_path.stem
            out_dir = root_out / vid_id
            try:
                _, summary = self.process_video(
                    video_path=v_path,
                    output_dir=out_dir,
                    video_id=vid_id,
                )
                results[vid_id] = summary
            except Exception as e:
                logger.error(f"Error processing video '{v_path.name}': {e}", exc_info=True)
                results[vid_id] = {"error": str(e), "source_video": str(v_path)}

        return results


def parse_args():
    parser = argparse.ArgumentParser(
        description="01_preprocessing: Extract frames and metadata from CCTV exam videos."
    )
    parser.add_argument(
        "--video",
        type=str,
        default=None,
        help="Path to a single video file to process.",
    )
    parser.add_argument(
        "--dir",
        type=str,
        default=None,
        help="Directory containing video files to process in batch.",
    )
    parser.add_argument(
        "--output",
        type=str,
        default="outputs/01_preprocessing",
        help="Output destination directory.",
    )
    parser.add_argument(
        "--fps",
        type=float,
        default=2.0,
        help="Sampling rate in frames per second (FPS). Default: 2.0. Use 0 or negative for native FPS.",
    )
    parser.add_argument(
        "--max-frames",
        type=int,
        default=None,
        help="Max frames to extract (for debugging/quick runs).",
    )
    parser.add_argument(
        "--clahe",
        action="store_true",
        help="Apply CLAHE contrast enhancement to extracted frames.",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Overwrite existing extracted frames instead of resuming.",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Enable verbose debug logging.",
    )
    return parser.parse_args()


def main():
    args = parse_args()
    log_level = logging.DEBUG if args.verbose else logging.INFO
    setup_logging(level=log_level)

    config = PreprocessingConfig(
        target_fps=args.fps if args.fps > 0 else None,
        max_frames=args.max_frames,
        apply_clahe=args.clahe,
        overwrite=args.overwrite,
        resume=not args.overwrite,
        default_output_root=args.output,
    )

    preprocessor = VideoPreprocessor(config=config)

    if args.video:
        frames, summary = preprocessor.process_video(
            video_path=args.video,
            output_dir=args.output if args.output != "outputs/01_preprocessing" else None,
        )
        print(f"\n[SUCCESS] Extracted {len(frames)} frames for video '{summary.get('video_id')}'.")
        print(f"Frames directory : {summary.get('output_directory')}/frames")
        print(f"Metadata file    : {summary.get('metadata_file')}\n")

    elif args.dir:
        results = preprocessor.process_directory(
            video_dir=args.dir,
            output_root=args.output,
        )
        print(f"\n[SUCCESS] Processed {len(results)} videos from directory '{args.dir}'.")
        for vid, s in results.items():
            count = s.get("extracted_frames_count", "ERROR")
            print(f"  * {vid}: {count} frames")

    else:
        print("[INFO] No --video or --dir provided. Run with --help for options.")
        sys.exit(0)


if __name__ == "__main__":
    main()
