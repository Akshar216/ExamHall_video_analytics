"""
Frame extraction module for 01_preprocessing stage.
Reads offline recorded CCTV videos using OpenCV, extracts frames at a configurable FPS,
preserves original frame indices, timestamps, and dimensions, and writes structured JSON metadata.
"""

import json
import logging
import math
import os
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import cv2
import numpy as np

try:
    from .config import PreprocessingConfig
except (ImportError, ValueError):
    current_dir = Path(__file__).resolve().parent
    if str(current_dir) not in sys.path:
        sys.path.insert(0, str(current_dir))
    from config import PreprocessingConfig

logger = logging.getLogger("01_preprocessing.frame_extractor")


@dataclass
class FrameMetadata:
    """Metadata record for an extracted video frame."""
    video_id: str
    frame_number: int
    timestamp: float
    width: int
    height: int
    file: str  # Relative path to frame file, e.g. "frames/frame_001250.jpg"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "video_id": self.video_id,
            "frame_number": self.frame_number,
            "timestamp": round(self.timestamp, 3),
            "width": self.width,
            "height": self.height,
            "file": self.file.replace("\\", "/"),
        }


class FrameExtractor:
    """
    Extracts frames and metadata from recorded CCTV video files.
    """

    def __init__(self, config: Optional[PreprocessingConfig] = None):
        self.config = config or PreprocessingConfig()
        self._clahe = None
        if self.config.apply_clahe:
            self._clahe = cv2.createCLAHE(
                clipLimit=self.config.clahe_clip_limit,
                tileGridSize=self.config.clahe_tile_grid_size,
            )

    def get_video_info(self, video_path: str) -> Dict[str, Any]:
        """
        Inspect video stream properties without reading all frames.
        """
        path_obj = Path(video_path)
        if not path_obj.exists():
            raise FileNotFoundError(f"Video file not found: {video_path}")

        cap = cv2.VideoCapture(str(path_obj))
        if not cap.isOpened():
            raise ValueError(f"Could not open video file via OpenCV: {video_path}")

        fps = cap.get(cv2.CAP_PROP_FPS)
        frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        fourcc = int(cap.get(cv2.CAP_PROP_FOURCC))
        codec = "".join([chr((fourcc >> 8 * i) & 0xFF) for i in range(4)])
        duration = frame_count / fps if fps > 0 else 0.0

        cap.release()

        return {
            "video_path": str(path_obj.resolve()),
            "filename": path_obj.name,
            "video_id": path_obj.stem,
            "fps": fps if fps > 0 else 30.0,
            "frame_count": frame_count,
            "width": width,
            "height": height,
            "duration_sec": round(duration, 3),
            "codec": codec,
        }

    def _apply_optional_enhancements(self, frame: np.ndarray) -> np.ndarray:
        """Apply optional preprocessing operations while preserving integrity."""
        out = frame

        # Optional CLAHE on Luminance channel
        if self._clahe is not None:
            lab = cv2.cvtColor(out, cv2.COLOR_BGR2LAB)
            l, a, b = cv2.split(lab)
            l_enhanced = self._clahe.apply(l)
            lab_enhanced = cv2.merge((l_enhanced, a, b))
            out = cv2.cvtColor(lab_enhanced, cv2.COLOR_LAB2BGR)

        # Optional resolution constraint (aspect ratio preserved)
        if self.config.max_dimension is not None:
            h, w = out.shape[:2]
            max_side = max(h, w)
            if max_side > self.config.max_dimension:
                scale = self.config.max_dimension / float(max_side)
                new_w = int(round(w * scale))
                new_h = int(round(h * scale))
                out = cv2.resize(out, (new_w, new_h), interpolation=cv2.INTER_AREA)

        return out

    def extract(
        self,
        video_path: str,
        output_dir: str,
        video_id: Optional[str] = None,
    ) -> Tuple[List[FrameMetadata], Dict[str, Any]]:
        """
        Extract frames from a video file according to configuration.

        Args:
            video_path: Path to the input video file (e.g. .mp4, .mkv, .avi)
            output_dir: Destination folder for output frames and metadata
            video_id: Unique identifier for the video (defaults to filename stem)

        Returns:
            Tuple of (List of FrameMetadata objects, Summary dictionary)
        """
        video_path_obj = Path(video_path)
        if not video_path_obj.exists():
            raise FileNotFoundError(f"Video file does not exist: {video_path}")

        video_id = video_id or video_path_obj.stem
        out_root = Path(output_dir)
        frames_dir = out_root / "frames"
        frames_dir.mkdir(parents=True, exist_ok=True)

        video_info = self.get_video_info(str(video_path_obj))
        native_fps = video_info["fps"]
        total_frames = video_info["frame_count"]
        orig_w = video_info["width"]
        orig_h = video_info["height"]

        target_fps = self.config.target_fps
        if target_fps is None or target_fps <= 0 or target_fps >= native_fps:
            sample_interval = 1
            effective_fps = native_fps
        else:
            sample_interval = max(1, int(round(native_fps / target_fps)))
            effective_fps = native_fps / sample_interval

        logger.info(
            f"Processing video '{video_id}' ({video_path_obj.name}): "
            f"{orig_w}x{orig_h} @ {native_fps:.2f} FPS. "
            f"Target sampling: every {sample_interval} frames (~{effective_fps:.2f} FPS)."
        )

        metadata_file = out_root / "frame_metadata.json"
        existing_metadata: Dict[int, FrameMetadata] = {}

        # Resume support: load existing metadata if resume is enabled and overwrite is False
        if self.config.resume and not self.config.overwrite and metadata_file.exists():
            try:
                with open(metadata_file, "r", encoding="utf-8") as f:
                    cached_data = json.load(f)
                    if isinstance(cached_data, list):
                        for item in cached_data:
                            f_num = item["frame_number"]
                            frame_rel = item["file"]
                            frame_full_path = out_root / frame_rel
                            if frame_full_path.exists() and frame_full_path.stat().st_size > 0:
                                existing_metadata[f_num] = FrameMetadata(
                                    video_id=item["video_id"],
                                    frame_number=f_num,
                                    timestamp=item["timestamp"],
                                    width=item["width"],
                                    height=item["height"],
                                    file=frame_rel,
                                )
                logger.info(f"Resume enabled: Found {len(existing_metadata)} previously extracted frames.")
            except Exception as e:
                logger.warning(f"Could not read existing metadata file for resume: {e}. Starting fresh.")
                existing_metadata.clear()

        cap = cv2.VideoCapture(str(video_path_obj))
        if not cap.isOpened():
            raise RuntimeError(f"Failed to open video file: {video_path}")

        extracted_metadata: List[FrameMetadata] = []
        raw_frame_index = 0
        saved_count = 0
        skipped_count = 0

        start_frame_limit = int(self.config.start_time_sec * native_fps)
        end_frame_limit = (
            int(self.config.end_time_sec * native_fps)
            if self.config.end_time_sec is not None
            else None
        )

        try:
            while True:
                ret, frame = cap.read()
                if not ret:
                    break

                current_frame_number = raw_frame_index
                raw_frame_index += 1

                # Check temporal boundaries
                if current_frame_number < start_frame_limit:
                    continue
                if end_frame_limit is not None and current_frame_number > end_frame_limit:
                    break

                # Sampling interval check
                if (current_frame_number - start_frame_limit) % sample_interval != 0:
                    continue

                # Max frames limit check
                if self.config.max_frames is not None and len(extracted_metadata) >= self.config.max_frames:
                    break

                timestamp = current_frame_number / native_fps
                rel_frame_filename = f"frames/frame_{current_frame_number:06d}.{self.config.output_format}"
                full_frame_path = out_root / rel_frame_filename

                # Check if already extracted (resume)
                if current_frame_number in existing_metadata and full_frame_path.exists():
                    extracted_metadata.append(existing_metadata[current_frame_number])
                    skipped_count += 1
                    continue

                # Process frame
                processed_frame = self._apply_optional_enhancements(frame)
                cur_h, cur_w = processed_frame.shape[:2]

                # Write frame to disk
                if self.config.output_format.lower() in ["jpg", "jpeg"]:
                    write_params = [int(cv2.IMWRITE_JPEG_QUALITY), int(self.config.jpeg_quality)]
                elif self.config.output_format.lower() == "png":
                    write_params = [int(cv2.IMWRITE_PNG_COMPRESSION), 3]
                else:
                    write_params = []

                success = cv2.imwrite(str(full_frame_path), processed_frame, write_params)
                if not success:
                    logger.error(f"Failed to write frame to {full_frame_path}")
                    continue

                meta_entry = FrameMetadata(
                    video_id=video_id,
                    frame_number=current_frame_number,
                    timestamp=timestamp,
                    width=cur_w,
                    height=cur_h,
                    file=rel_frame_filename,
                )
                extracted_metadata.append(meta_entry)
                saved_count += 1

        finally:
            cap.release()

        # Save metadata JSON file (list of frame dicts matching specification)
        metadata_list = [m.to_dict() for m in extracted_metadata]
        with open(metadata_file, "w", encoding="utf-8") as f:
            json.dump(metadata_list, f, indent=2)

        # Save video summary JSON
        summary = {
            "video_id": video_id,
            "source_video": str(video_path_obj.resolve()),
            "native_fps": round(native_fps, 2),
            "extracted_fps": round(effective_fps, 2),
            "sample_interval": sample_interval,
            "total_video_frames": total_frames,
            "decoded_video_frames": raw_frame_index,
            "extracted_frames_count": len(extracted_metadata),
            "newly_saved_frames": saved_count,
            "reused_cached_frames": skipped_count,
            "duration_sec": video_info["duration_sec"],
            "original_width": orig_w,
            "original_height": orig_h,
            "output_directory": str(out_root.resolve()),
            "metadata_file": str(metadata_file.resolve()),
        }

        summary_file = out_root / "video_summary.json"
        with open(summary_file, "w", encoding="utf-8") as f:
            json.dump(summary, f, indent=2)

        logger.info(
            f"Extraction complete for '{video_id}': "
            f"{len(extracted_metadata)} frames total ({saved_count} newly saved, {skipped_count} reused). "
            f"Metadata saved to {metadata_file}"
        )

        return extracted_metadata, summary
