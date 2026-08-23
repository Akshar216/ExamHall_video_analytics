"""
Region of Interest (ROI) generation module for 04_roi_generation stage.
Aggregates motion regions & motion estimation dynamics from Stages 2 and 3,
merges spatial clusters, applies safe boundary expansion/padding,
clamps to original frame dimensions, and prepares clean ROIs for RF-DETR.
"""

import json
import logging
import math
import os
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

import cv2
import numpy as np

try:
    from .config import ROIGenerationConfig
except (ImportError, ValueError):
    current_dir = Path(__file__).resolve().parent
    if str(current_dir) not in sys.path:
        sys.path.insert(0, str(current_dir))
    from config import ROIGenerationConfig

logger = logging.getLogger("04_roi_generation")


@dataclass
class ROIDefinition:
    """Single ROI definition with bounding box and area."""
    bbox: List[int]  # [x1, y1, x2, y2]
    area: int
    is_fallback: bool = False

    def to_dict(self) -> Dict[str, Any]:
        res = {
            "bbox": [int(v) for v in self.bbox],
            "area": int(self.area),
        }
        if self.is_fallback:
            res["is_fallback"] = True
        return res


@dataclass
class FrameROIResult:
    """Complete ROI result for a single video frame."""
    frame_number: int
    timestamp: float
    rois: List[ROIDefinition]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "frame_number": self.frame_number,
            "timestamp": round(self.timestamp, 3),
            "rois": [r.to_dict() for r in self.rois],
        }


def _box_distance(box1: List[int], box2: List[int]) -> float:
    """
    Calculate minimum distance between two rectangles [x1, y1, x2, y2].
    Returns 0.0 if they overlap or touch.
    """
    left = max(box1[0], box2[0])
    right = min(box1[2], box2[2])
    top = max(box1[1], box2[1])
    bottom = min(box1[3], box2[3])

    if left <= right and top <= bottom:
        return 0.0  # Overlap

    dx = max(0, left - right)
    dy = max(0, top - bottom)
    return math.sqrt(dx * dx + dy * dy)


def cluster_nearby_boxes(boxes: List[List[int]], distance_threshold: float = 40.0) -> List[List[int]]:
    """
    Cluster and merge bounding boxes that are separated by less than distance_threshold.
    """
    if not boxes or len(boxes) <= 1:
        return boxes

    working = [list(b) for b in boxes]
    merged = []

    while working:
        curr = working.pop(0)
        has_merged = False
        remaining = []

        for other in working:
            if _box_distance(curr, other) <= distance_threshold:
                # Merge into enclosing bounding box
                curr[0] = min(curr[0], other[0])
                curr[1] = min(curr[1], other[1])
                curr[2] = max(curr[2], other[2])
                curr[3] = max(curr[3], other[3])
                has_merged = True
            else:
                remaining.append(other)

        working = remaining
        if has_merged:
            working.insert(0, curr)
        else:
            merged.append(curr)

    return merged


class ROIGenerator:
    """
    Generates optimized Regions of Interest from motion information.
    """

    def __init__(self, config: Optional[ROIGenerationConfig] = None):
        self.config = config or ROIGenerationConfig()

    def expand_and_clamp_roi(
        self,
        box: List[int],
        frame_width: int,
        frame_height: int,
    ) -> List[int]:
        """
        Expand bounding box by configurable padding and clamp strictly to image boundaries.

        Args:
            box: Input [x1, y1, x2, y2]
            frame_width: Original image width
            frame_height: Original image height

        Returns:
            Padded and clamped [x1, y1, x2, y2]
        """
        x1, y1, x2, y2 = box
        bw = max(1, x2 - x1)
        bh = max(1, y2 - y1)

        # Proportional padding with min/max clamps
        pad_x = int(round(bw * self.config.padding_ratio))
        pad_y = int(round(bh * self.config.padding_ratio))

        pad_x = max(self.config.min_padding_px, min(self.config.max_padding_px, pad_x))
        pad_y = max(self.config.min_padding_px, min(self.config.max_padding_px, pad_y))

        # Expand and clamp to frame boundaries
        new_x1 = max(0, x1 - pad_x)
        new_y1 = max(0, y1 - pad_y)
        new_x2 = min(frame_width, x2 + pad_x)
        new_y2 = min(frame_height, y2 + pad_y)

        # Ensure valid non-zero rectangle
        new_x2 = max(new_x1 + 1, new_x2)
        new_y2 = max(new_y1 + 1, new_y2)

        return [new_x1, new_y1, new_x2, new_y2]

    def generate_rois_for_frame(
        self,
        raw_boxes: List[List[int]],
        frame_width: int,
        frame_height: int,
        frame_number: int,
        timestamp: float,
    ) -> FrameROIResult:
        """
        Generate cleaned, expanded, and merged ROIs for a single frame.
        """
        total_frame_area = frame_width * frame_height

        if not raw_boxes:
            if self.config.fallback_to_full_frame:
                fallback_roi = ROIDefinition(
                    bbox=[0, 0, frame_width, frame_height],
                    area=total_frame_area,
                    is_fallback=True,
                )
                return FrameROIResult(
                    frame_number=frame_number,
                    timestamp=timestamp,
                    rois=[fallback_roi],
                )
            return FrameROIResult(
                frame_number=frame_number,
                timestamp=timestamp,
                rois=[],
            )

        # 1. Cluster nearby motion boxes
        clustered = cluster_nearby_boxes(
            raw_boxes,
            distance_threshold=self.config.cluster_distance_threshold,
        )

        # 2. Apply expansion padding and boundary clamping
        padded_boxes = [
            self.expand_and_clamp_roi(b, frame_width, frame_height)
            for b in clustered
        ]

        # 3. Merge boxes that now overlap after padding expansion
        final_boxes = cluster_nearby_boxes(
            padded_boxes,
            distance_threshold=0.0,  # 0.0 merges intersecting/overlapping boxes
        )

        # 4. Filter by area
        valid_rois: List[ROIDefinition] = []
        max_allowed_area = total_frame_area * self.config.max_roi_area_ratio

        for box in final_boxes:
            w = box[2] - box[0]
            h = box[3] - box[1]
            area = w * h

            if area < self.config.min_roi_area or area > max_allowed_area:
                continue

            valid_rois.append(ROIDefinition(bbox=box, area=area))

        # Sort by area descending and limit max ROIs per frame
        valid_rois.sort(key=lambda r: r.area, reverse=True)
        if len(valid_rois) > self.config.max_rois_per_frame:
            valid_rois = valid_rois[: self.config.max_rois_per_frame]

        # 5. Check if fallback is needed when no ROIs survived filtering
        if not valid_rois and self.config.fallback_to_full_frame:
            valid_rois.append(
                ROIDefinition(
                    bbox=[0, 0, frame_width, frame_height],
                    area=total_frame_area,
                    is_fallback=True,
                )
            )

        return FrameROIResult(
            frame_number=frame_number,
            timestamp=timestamp,
            rois=valid_rois,
        )

    def process_pipeline_data(
        self,
        preprocessing_dir: Union[str, Path],
        motion_estimation_dir: Optional[Union[str, Path]] = None,
        motion_detection_dir: Optional[Union[str, Path]] = None,
        output_dir: Optional[Union[str, Path]] = None,
    ) -> Tuple[List[FrameROIResult], Dict[str, Any]]:
        """
        Run ROI generation over frames from 01_preprocessing using Stage 3 (or Stage 2) results.

        Args:
            preprocessing_dir: Directory containing frame_metadata.json and frames/
            motion_estimation_dir: Directory containing motion_estimation.json (preferred)
            motion_detection_dir: Directory containing motion_detection.json (fallback)
            output_dir: Destination folder for roi_generation.json

        Returns:
            Tuple of (List of FrameROIResult objects, Summary dictionary)
        """
        prep_path = Path(preprocessing_dir)
        meta_file = prep_path / "frame_metadata.json"
        if not meta_file.exists():
            raise FileNotFoundError(f"frame_metadata.json not found in {prep_path}")

        with open(meta_file, "r", encoding="utf-8") as f:
            frame_records = json.load(f)

        # Load motion regions from estimation (Stage 3) or detection (Stage 2)
        motion_file = None
        if motion_estimation_dir is not None:
            cand = Path(motion_estimation_dir) / "motion_estimation.json"
            if cand.exists():
                motion_file = cand
        if motion_file is None and motion_detection_dir is not None:
            cand = Path(motion_detection_dir) / "motion_detection.json"
            if cand.exists():
                motion_file = cand

        if motion_file is None:
            raise FileNotFoundError(
                "Neither motion_estimation.json nor motion_detection.json found. "
                "Provide a valid --est-dir or --motion-dir."
            )

        with open(motion_file, "r", encoding="utf-8") as f:
            motion_records = json.load(f)

        motion_by_frame: Dict[int, List[List[int]]] = {
            m["frame_number"]: m.get("motion_regions", []) for m in motion_records
        }

        video_id = prep_path.name
        out_root = Path(output_dir or (Path(self.config.default_output_root) / video_id))
        out_root.mkdir(parents=True, exist_ok=True)

        annotated_dir = out_root / "annotated_rois"
        if self.config.save_annotated_rois:
            annotated_dir.mkdir(parents=True, exist_ok=True)

        logger.info(
            f"Starting ROI generation for '{video_id}' across {len(frame_records)} frames. "
            f"Padding ratio: {self.config.padding_ratio} | Min Area: {self.config.min_roi_area} px."
        )

        results: List[FrameROIResult] = []
        frames_with_rois = 0
        total_rois_count = 0

        for item in frame_records:
            f_num = item["frame_number"]
            t_sec = item["timestamp"]
            w = item["width"]
            h = item["height"]
            rel_file = item["file"]

            candidate_boxes = motion_by_frame.get(f_num, [])
            roi_res = self.generate_rois_for_frame(
                raw_boxes=candidate_boxes,
                frame_width=w,
                frame_height=h,
                frame_number=f_num,
                timestamp=t_sec,
            )

            results.append(roi_res)
            if roi_res.rois:
                frames_with_rois += 1
                total_rois_count += len(roi_res.rois)

            # Optional visual debugging
            if self.config.save_annotated_rois and roi_res.rois:
                full_frame_path = prep_path / rel_file
                if full_frame_path.exists():
                    frame_img = cv2.imread(str(full_frame_path))
                    if frame_img is not None:
                        for idx, r in enumerate(roi_res.rois):
                            b = r.bbox
                            cv2.rectangle(
                                frame_img,
                                (b[0], b[1]),
                                (b[2], b[3]),
                                (255, 0, 0),  # Blue bounding box for ROI
                                2,
                            )
                            cv2.putText(
                                frame_img,
                                f"ROI {idx+1} ({r.area}px)",
                                (b[0], max(b[1] - 5, 15)),
                                cv2.FONT_HERSHEY_SIMPLEX,
                                0.6,
                                (255, 0, 0),
                                2,
                            )
                        cv2.imwrite(
                            str(annotated_dir / f"roi_{f_num:06d}.jpg"),
                            frame_img,
                        )

        # Write output JSON matching exact schema
        out_data = [r.to_dict() for r in results]
        out_json_path = out_root / "roi_generation.json"
        with open(out_json_path, "w", encoding="utf-8") as f:
            json.dump(out_data, f, indent=2)

        summary = {
            "video_id": video_id,
            "preprocessing_directory": str(prep_path.resolve()),
            "motion_source_file": str(motion_file.resolve()),
            "total_frames_processed": len(results),
            "frames_with_rois": frames_with_rois,
            "frames_without_rois": len(results) - frames_with_rois,
            "total_rois_generated": total_rois_count,
            "average_rois_per_active_frame": round(
                total_rois_count / float(frames_with_rois), 2
            ) if frames_with_rois > 0 else 0.0,
            "config": self.config.to_dict(),
            "output_json": str(out_json_path.resolve()),
        }

        summary_path = out_root / "roi_summary.json"
        with open(summary_path, "w", encoding="utf-8") as f:
            json.dump(summary, f, indent=2)

        logger.info(
            f"ROI generation completed for '{video_id}': "
            f"{frames_with_rois}/{len(results)} frames contain ROIs. "
            f"Total ROIs: {total_rois_count}. Results saved to {out_json_path}"
        )

        return results, summary
