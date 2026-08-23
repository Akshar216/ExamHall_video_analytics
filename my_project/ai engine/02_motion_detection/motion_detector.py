"""
Motion detection module for 02_motion_detection stage.
Consumes preprocessed frames from 01_preprocessing, performs background subtraction /
morphological analysis, and identifies bounding boxes of meaningful movement.
"""

import json
import logging
import os
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

import cv2
import numpy as np

try:
    from .config import MotionDetectionConfig
except (ImportError, ValueError):
    current_dir = Path(__file__).resolve().parent
    if str(current_dir) not in sys.path:
        sys.path.insert(0, str(current_dir))
    from config import MotionDetectionConfig

logger = logging.getLogger("02_motion_detection")


@dataclass
class MotionFrameResult:
    """Motion detection result for a single frame."""
    frame_number: int
    timestamp: float
    motion_regions: List[List[int]]  # List of [x1, y1, x2, y2] coordinates

    def to_dict(self) -> Dict[str, Any]:
        return {
            "frame_number": self.frame_number,
            "timestamp": round(self.timestamp, 3),
            "motion_regions": self.motion_regions,
        }


def _box_area(box: List[int]) -> int:
    """Calculate width * height of [x1, y1, x2, y2]."""
    w = max(0, box[2] - box[0])
    h = max(0, box[3] - box[1])
    return w * h


def _boxes_intersect_or_overlap(box_a: List[int], box_b: List[int], threshold_iou: float = 0.1) -> bool:
    """Check if two boxes overlap significantly or intersect."""
    x1 = max(box_a[0], box_b[0])
    y1 = max(box_a[1], box_b[1])
    x2 = min(box_a[2], box_b[2])
    y2 = min(box_a[3], box_b[3])

    if x2 <= x1 or y2 <= y1:
        return False

    intersection = (x2 - x1) * (y2 - y1)
    area_a = _box_area(box_a)
    area_b = _box_area(box_b)
    union = area_a + area_b - intersection

    if union <= 0:
        return False

    iou = intersection / float(union)
    overlap_ratio_a = intersection / float(area_a) if area_a > 0 else 0.0
    overlap_ratio_b = intersection / float(area_b) if area_b > 0 else 0.0

    # Overlap if IoU exceeds threshold or one box is mostly enclosed in the other
    return (iou >= threshold_iou) or (overlap_ratio_a > 0.6) or (overlap_ratio_b > 0.6)


def merge_bounding_boxes(boxes: List[List[int]], threshold_iou: float = 0.1) -> List[List[int]]:
    """
    Merge overlapping or heavily intersecting bounding boxes into enclosing bounds.
    """
    if not boxes or len(boxes) <= 1:
        return boxes

    merged = []
    working_boxes = [list(b) for b in boxes]

    while working_boxes:
        curr = working_boxes.pop(0)
        has_merged = False
        remaining = []

        for other in working_boxes:
            if _boxes_intersect_or_overlap(curr, other, threshold_iou):
                # Union box
                curr[0] = min(curr[0], other[0])
                curr[1] = min(curr[1], other[1])
                curr[2] = max(curr[2], other[2])
                curr[3] = max(curr[3], other[3])
                has_merged = True
            else:
                remaining.append(other)

        working_boxes = remaining
        if has_merged:
            # Re-insert curr to check if merged box overlaps with other remaining boxes
            working_boxes.insert(0, curr)
        else:
            merged.append(curr)

    return merged


class MotionDetector:
    """
    Detects motion regions across frames using background subtraction and contour analysis.
    """

    def __init__(self, config: Optional[MotionDetectionConfig] = None):
        self.config = config or MotionDetectionConfig()
        self._init_subtractor()
        self._kernel = cv2.getStructuringElement(
            cv2.MORPH_RECT,
            self.config.morph_kernel_size,
        )
        self._prev_frame_gray: Optional[np.ndarray] = None

    def _init_subtractor(self) -> None:
        """Initialize the requested background subtraction algorithm."""
        method_upper = self.config.method.upper()
        if method_upper == "MOG2":
            self._subtractor = cv2.createBackgroundSubtractorMOG2(
                history=self.config.history,
                varThreshold=self.config.var_threshold,
                detectShadows=self.config.detect_shadows,
            )
        elif method_upper == "KNN":
            self._subtractor = cv2.createBackgroundSubtractorKNN(
                history=self.config.history,
                dist2Threshold=self.config.dist2_threshold,
                detectShadows=self.config.detect_shadows,
            )
        elif method_upper == "FRAME_DIFF":
            self._subtractor = None
        else:
            raise ValueError(f"Unsupported motion detection method: {self.config.method}. Use MOG2, KNN, or FRAME_DIFF.")

    def reset(self) -> None:
        """Reset internal history and state (e.g. for a new video stream)."""
        self._init_subtractor()
        self._prev_frame_gray = None

    def detect_in_frame(self, frame_bgr: np.ndarray) -> Tuple[List[List[int]], np.ndarray]:
        """
        Process a single frame image and return detected motion bounding boxes.

        Args:
            frame_bgr: BGR image numpy array from OpenCV

        Returns:
            Tuple of (List of [x1, y1, x2, y2] bounding boxes, binary motion mask)
        """
        h, w = frame_bgr.shape[:2]
        total_frame_area = w * h

        # 1. Pre-filtering: Gaussian Blur
        blurred = cv2.GaussianBlur(
            frame_bgr,
            self.config.gaussian_blur_kernel,
            self.config.gaussian_blur_sigma,
        )

        # 2. Foreground Mask Computation
        if self._subtractor is not None:
            fg_mask = self._subtractor.apply(
                blurred,
                learningRate=self.config.learning_rate,
            )
            # If shadow detection is enabled, threshold out shadows (val 127) keeping real motion (val 255)
            _, binary_mask = cv2.threshold(fg_mask, 200, 255, cv2.THRESH_BINARY)
        else:
            # Simple absolute frame differencing fallback
            gray = cv2.cvtColor(blurred, cv2.COLOR_BGR2GRAY)
            if self._prev_frame_gray is None:
                self._prev_frame_gray = gray
                return [], np.zeros((h, w), dtype=np.uint8)

            diff = cv2.absdiff(self._prev_frame_gray, gray)
            self._prev_frame_gray = gray
            _, binary_mask = cv2.threshold(diff, 25, 255, cv2.THRESH_BINARY)

        # 3. Morphological Operations: Close to bridge disconnected components, Dilate to expand
        morphed = cv2.morphologyEx(
            binary_mask,
            cv2.MORPH_CLOSE,
            self._kernel,
            iterations=self.config.morph_iterations,
        )
        morphed = cv2.dilate(
            morphed,
            self._kernel,
            iterations=1,
        )

        # Apply exclusion zones to ignore timestamps/overlays
        if hasattr(self.config, 'exclusion_zones') and self.config.exclusion_zones:
            for zone in self.config.exclusion_zones:
                zx1, zy1, zx2, zy2 = zone
                # Ensure within bounds
                zx1, zy1 = max(0, zx1), max(0, zy1)
                zx2, zy2 = min(w, zx2), min(h, zy2)
                morphed[zy1:zy2, zx1:zx2] = 0

        # 4. Find Contours
        contours, _ = cv2.findContours(
            morphed,
            cv2.RETR_EXTERNAL,
            cv2.CHAIN_APPROX_SIMPLE,
        )

        candidate_boxes: List[List[int]] = []
        max_allowed_area = total_frame_area * self.config.max_region_area_ratio

        for cnt in contours:
            area = cv2.contourArea(cnt)
            # Filter out tiny noise contours or massive whole-frame flashes
            if area < self.config.min_region_area or area > max_allowed_area:
                continue

            x, y, cw, ch = cv2.boundingRect(cnt)
            
            # Apply padding so the box encapsulates the whole object and merges easily
            pad = getattr(self.config, 'box_padding_px', 20)
            x1 = max(0, x - pad)
            y1 = max(0, y - pad)
            x2 = min(w, x + cw + pad)
            y2 = min(h, y + ch + pad)

            candidate_boxes.append([x1, y1, x2, y2])

        # 5. Merge Overlapping/Adjacent Regions
        if self.config.merge_overlapping_boxes:
            final_boxes = merge_bounding_boxes(
                candidate_boxes,
                threshold_iou=self.config.merge_iou_threshold,
            )
        else:
            final_boxes = candidate_boxes

        return final_boxes, morphed

    def process_preprocessed_directory(
        self,
        input_dir: Union[str, Path],
        output_dir: Optional[Union[str, Path]] = None,
    ) -> Tuple[List[MotionFrameResult], Dict[str, Any]]:
        """
        Run motion detection over frames extracted in 01_preprocessing.

        Args:
            input_dir: Directory containing frame_metadata.json and frames/ folder
            output_dir: Output folder for motion detection JSON results

        Returns:
            Tuple of (List of MotionFrameResult objects, Summary dictionary)
        """
        in_path = Path(input_dir)
        meta_file = in_path / "frame_metadata.json"

        if not meta_file.exists():
            raise FileNotFoundError(
                f"frame_metadata.json not found in input directory: {in_path}. "
                f"Run 01_preprocessing first."
            )

        with open(meta_file, "r", encoding="utf-8") as f:
            frame_records = json.load(f)

        if not isinstance(frame_records, list):
            raise ValueError(f"Expected a list of records in {meta_file}")

        video_id = in_path.name
        out_root = Path(output_dir or (Path(self.config.default_output_root) / video_id))
        out_root.mkdir(parents=True, exist_ok=True)

        masks_dir = out_root / "masks"
        annotated_dir = out_root / "annotated"
        if self.config.save_motion_masks:
            masks_dir.mkdir(parents=True, exist_ok=True)
        if self.config.save_annotated_frames:
            annotated_dir.mkdir(parents=True, exist_ok=True)

        logger.info(
            f"Starting motion detection for '{video_id}' across {len(frame_records)} frames. "
            f"Method: {self.config.method} | Min Area: {self.config.min_region_area} px."
        )

        self.reset()
        results: List[MotionFrameResult] = []
        frames_with_motion = 0
        total_regions_count = 0

        for item in frame_records:
            f_num = item["frame_number"]
            t_sec = item["timestamp"]
            rel_file = item["file"]
            full_frame_path = in_path / rel_file

            if not full_frame_path.exists():
                logger.warning(f"Frame file missing: {full_frame_path}. Skipping.")
                continue

            frame_bgr = cv2.imread(str(full_frame_path))
            if frame_bgr is None:
                logger.warning(f"Could not read frame image: {full_frame_path}. Skipping.")
                continue

            regions, mask = self.detect_in_frame(frame_bgr)

            if regions:
                frames_with_motion += 1
                total_regions_count += len(regions)

            # Optional visual debugging
            if self.config.save_motion_masks:
                mask_out = masks_dir / f"mask_{f_num:06d}.png"
                cv2.imwrite(str(mask_out), mask)

            if self.config.save_annotated_frames and regions:
                annotated = frame_bgr.copy()
                for box in regions:
                    cv2.rectangle(
                        annotated,
                        (box[0], box[1]),
                        (box[2], box[3]),
                        (0, 255, 0),
                        2,
                    )
                cv2.imwrite(str(annotated_dir / f"annotated_{f_num:06d}.jpg"), annotated)

            results.append(
                MotionFrameResult(
                    frame_number=f_num,
                    timestamp=t_sec,
                    motion_regions=regions,
                )
            )

        # Write output motion detection JSON (matching exact user specification)
        output_data = [r.to_dict() for r in results]
        out_json_path = out_root / "motion_detection.json"
        with open(out_json_path, "w", encoding="utf-8") as f:
            json.dump(output_data, f, indent=2)

        # Write summary
        summary = {
            "video_id": video_id,
            "input_directory": str(in_path.resolve()),
            "total_frames_processed": len(results),
            "frames_with_motion": frames_with_motion,
            "frames_without_motion": len(results) - frames_with_motion,
            "total_motion_regions": total_regions_count,
            "average_regions_per_motion_frame": round(
                total_regions_count / float(frames_with_motion), 2
            ) if frames_with_motion > 0 else 0.0,
            "config": self.config.to_dict(),
            "output_json": str(out_json_path.resolve()),
        }

        summary_path = out_root / "motion_summary.json"
        with open(summary_path, "w", encoding="utf-8") as f:
            json.dump(summary, f, indent=2)

        logger.info(
            f"Motion detection completed for '{video_id}': "
            f"{frames_with_motion}/{len(results)} frames contain motion. "
            f"Results saved to {out_json_path}"
        )

        return results, summary
