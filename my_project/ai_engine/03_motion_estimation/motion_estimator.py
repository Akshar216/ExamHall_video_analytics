"""
Motion estimation and optical flow module for 03_motion_estimation stage.
Consumes preprocessed frames from 01_preprocessing and motion bounding boxes from 02_motion_detection,
computes inter-frame motion vectors / velocities, and prunes spurious static motion regions.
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
    from .config import MotionEstimationConfig
except (ImportError, ValueError):
    current_dir = Path(__file__).resolve().parent
    if str(current_dir) not in sys.path:
        sys.path.insert(0, str(current_dir))
    from config import MotionEstimationConfig

logger = logging.getLogger("03_motion_estimation")


@dataclass
class MotionVector:
    """Sampled motion vector with position and velocity components."""
    x: int
    y: int
    vx: float
    vy: float
    magnitude: float
    angle_deg: float

    def to_dict(self) -> Dict[str, Any]:
        return {
            "x": int(self.x),
            "y": int(self.y),
            "vx": round(float(self.vx), 2),
            "vy": round(float(self.vy), 2),
            "magnitude": round(float(self.magnitude), 2),
            "angle_deg": round(float(self.angle_deg), 1),
        }


@dataclass
class MotionEstimationResult:
    """Motion estimation result for a single frame."""
    frame_number: int
    timestamp: float
    motion_regions: List[List[int]]
    motion_vectors: List[Dict[str, Any]]
    mean_velocity: Optional[List[float]] = None  # [mean_vx, mean_vy]

    def to_dict(self) -> Dict[str, Any]:
        res = {
            "frame_number": self.frame_number,
            "timestamp": round(self.timestamp, 3),
            "motion_regions": self.motion_regions,
            "motion_vectors": self.motion_vectors,
        }
        if self.mean_velocity is not None:
            res["mean_velocity"] = [round(v, 2) for v in self.mean_velocity]
        return res


class MotionEstimator:
    """
    Estimates motion magnitude, direction vectors, and inter-frame dynamics using Optical Flow.
    """

    def __init__(self, config: Optional[MotionEstimationConfig] = None):
        self.config = config or MotionEstimationConfig()
        self._init_flow_engine()
        self._prev_frame_gray: Optional[np.ndarray] = None

    def _init_flow_engine(self) -> None:
        """Initialize OpenCV Optical Flow engine."""
        method_upper = self.config.method.upper()
        if method_upper == "DIS":
            preset = cv2.DISOPTICAL_FLOW_PRESET_FAST
            if self.config.dis_preset.upper() == "MEDIUM":
                preset = cv2.DISOPTICAL_FLOW_PRESET_MEDIUM
            elif self.config.dis_preset.upper() == "ULTRAFAST":
                preset = cv2.DISOPTICAL_FLOW_PRESET_ULTRAFAST
            self._dis_flow = cv2.DISOpticalFlow.create(preset)
        else:
            self._dis_flow = None

    def reset(self) -> None:
        """Reset internal temporal tracking state."""
        self._prev_frame_gray = None

    def compute_optical_flow(
        self,
        curr_gray: np.ndarray,
    ) -> Optional[np.ndarray]:
        """
        Compute dense optical flow between previous and current grayscale frames.

        Returns:
            Flow array of shape (H, W, 2) where flow[..., 0]=vx, flow[..., 1]=vy, or None if first frame.
        """
        if self._prev_frame_gray is None:
            self._prev_frame_gray = curr_gray.copy()
            return None

        if self._dis_flow is not None:
            flow = self._dis_flow.calc(self._prev_frame_gray, curr_gray, None)
        else:
            flow = cv2.calcOpticalFlowFarneback(
                self._prev_frame_gray,
                curr_gray,
                None,
                pyr_scale=self.config.pyr_scale,
                levels=self.config.levels,
                winsize=self.config.winsize,
                iterations=self.config.iterations,
                poly_n=self.config.poly_n,
                poly_sigma=self.config.poly_sigma,
                flags=0,
            )

        self._prev_frame_gray = curr_gray.copy()
        return flow

    def analyze_frame_motion(
        self,
        frame_bgr: np.ndarray,
        candidate_regions: List[List[int]],
        frame_number: int,
        timestamp: float,
    ) -> MotionEstimationResult:
        """
        Analyze motion dynamics for candidate regions in a frame.

        Args:
            frame_bgr: Current frame BGR image
            candidate_regions: List of [x1, y1, x2, y2] from Stage 2
            frame_number: Frame index
            timestamp: Frame timestamp in seconds

        Returns:
            MotionEstimationResult object
        """
        curr_gray = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY)
        flow = self.compute_optical_flow(curr_gray)

        # For the very first frame where no previous frame exists
        if flow is None or not candidate_regions:
            return MotionEstimationResult(
                frame_number=frame_number,
                timestamp=timestamp,
                motion_regions=candidate_regions,
                motion_vectors=[],
                mean_velocity=[0.0, 0.0],
            )

        h, w = curr_gray.shape[:2]
        vx = flow[..., 0]
        vy = flow[..., 1]
        magnitude = np.sqrt(vx**2 + vy**2)
        angle_deg = (np.arctan2(vy, vx) * 180.0 / np.pi) % 360.0

        validated_regions: List[List[int]] = []
        collected_vectors: List[Dict[str, Any]] = []
        all_vx: List[float] = []
        all_vy: List[float] = []

        step = max(4, self.config.vector_grid_step)
        min_mag = self.config.min_magnitude_threshold
        max_mag = self.config.max_magnitude_threshold

        for box in candidate_regions:
            x1, y1, x2, y2 = box
            # Clamp coordinates to frame boundaries
            x1 = max(0, min(w - 1, x1))
            y1 = max(0, min(h - 1, y1))
            x2 = max(x1 + 1, min(w, x2))
            y2 = max(y1 + 1, min(h, y2))

            sub_mag = magnitude[y1:y2, x1:x2]
            active_mask = (sub_mag >= min_mag) & (sub_mag <= max_mag)
            active_ratio = np.mean(active_mask)

            # Filter out static regions (e.g. false positives with 0 real displacement)
            if self.config.filter_static_regions and active_ratio < self.config.min_active_pixel_ratio:
                logger.debug(
                    f"Frame {frame_number}: Region [{x1}, {y1}, {x2}, {y2}] filtered out "
                    f"(active ratio {active_ratio:.3f} < {self.config.min_active_pixel_ratio})"
                )
                continue

            validated_regions.append([x1, y1, x2, y2])

            # Sample representative motion vectors across a regular grid within the region
            for py in range(y1, y2, step):
                for px in range(x1, x2, step):
                    m_val = magnitude[py, px]
                    if min_mag <= m_val <= max_mag:
                        vx_val = vx[py, px]
                        vy_val = vy[py, px]
                        ang_val = angle_deg[py, px]

                        vec = MotionVector(
                            x=px,
                            y=py,
                            vx=vx_val,
                            vy=vy_val,
                            magnitude=m_val,
                            angle_deg=ang_val,
                        )
                        collected_vectors.append(vec.to_dict())
                        all_vx.append(vx_val)
                        all_vy.append(vy_val)

        mean_vel = [
            float(np.mean(all_vx)) if all_vx else 0.0,
            float(np.mean(all_vy)) if all_vy else 0.0,
        ]

        return MotionEstimationResult(
            frame_number=frame_number,
            timestamp=timestamp,
            motion_regions=validated_regions,
            motion_vectors=collected_vectors,
            mean_velocity=mean_vel,
        )

    def process_sequence(
        self,
        preprocessing_dir: Union[str, Path],
        motion_detection_dir: Union[str, Path],
        output_dir: Optional[Union[str, Path]] = None,
    ) -> Tuple[List[MotionEstimationResult], Dict[str, Any]]:
        """
        Run motion estimation over frames from 01_preprocessing using regions from 02_motion_detection.

        Args:
            preprocessing_dir: Directory containing frame_metadata.json and frames/
            motion_detection_dir: Directory containing motion_detection.json
            output_dir: Output folder for motion_estimation.json

        Returns:
            Tuple of (List of MotionEstimationResult objects, Summary dictionary)
        """
        prep_path = Path(preprocessing_dir)
        motion_path = Path(motion_detection_dir)

        meta_file = prep_path / "frame_metadata.json"
        motion_file = motion_path / "motion_detection.json"

        if not meta_file.exists():
            raise FileNotFoundError(f"frame_metadata.json not found in {prep_path}")
        if not motion_file.exists():
            raise FileNotFoundError(f"motion_detection.json not found in {motion_path}")

        with open(meta_file, "r", encoding="utf-8") as f:
            frame_records = json.load(f)
        with open(motion_file, "r", encoding="utf-8") as f:
            motion_records = json.load(f)

        # Index motion detection by frame_number
        motion_by_frame: Dict[int, List[List[int]]] = {
            m["frame_number"]: m.get("motion_regions", []) for m in motion_records
        }

        video_id = prep_path.name
        out_root = Path(output_dir or (Path(self.config.default_output_root) / video_id))
        out_root.mkdir(parents=True, exist_ok=True)

        logger.info(
            f"Starting motion estimation for '{video_id}' across {len(frame_records)} frames. "
            f"Method: {self.config.method} | Grid step: {self.config.vector_grid_step} px."
        )

        self.reset()
        results: List[MotionEstimationResult] = []
        total_vectors_count = 0
        total_validated_regions = 0

        for item in frame_records:
            f_num = item["frame_number"]
            t_sec = item["timestamp"]
            rel_file = item["file"]
            full_frame_path = prep_path / rel_file

            if not full_frame_path.exists():
                logger.warning(f"Frame missing: {full_frame_path}. Skipping.")
                continue

            frame_bgr = cv2.imread(str(full_frame_path))
            if frame_bgr is None:
                logger.warning(f"Unreadable frame image: {full_frame_path}. Skipping.")
                continue

            candidate_boxes = motion_by_frame.get(f_num, [])

            est_result = self.analyze_frame_motion(
                frame_bgr=frame_bgr,
                candidate_regions=candidate_boxes,
                frame_number=f_num,
                timestamp=t_sec,
            )

            results.append(est_result)
            total_vectors_count += len(est_result.motion_vectors)
            total_validated_regions += len(est_result.motion_regions)

        # Write output JSON matching exact schema
        out_data = [r.to_dict() for r in results]
        out_json_path = out_root / "motion_estimation.json"
        with open(out_json_path, "w", encoding="utf-8") as f:
            json.dump(out_data, f, indent=2)

        summary = {
            "video_id": video_id,
            "preprocessing_directory": str(prep_path.resolve()),
            "motion_detection_directory": str(motion_path.resolve()),
            "total_frames_processed": len(results),
            "total_validated_regions": total_validated_regions,
            "total_motion_vectors_extracted": total_vectors_count,
            "average_vectors_per_frame": round(
                total_vectors_count / float(len(results)), 2
            ) if results else 0.0,
            "config": self.config.to_dict(),
            "output_json": str(out_json_path.resolve()),
        }

        summary_path = out_root / "motion_estimation_summary.json"
        with open(summary_path, "w", encoding="utf-8") as f:
            json.dump(summary, f, indent=2)

        logger.info(
            f"Motion estimation completed for '{video_id}': "
            f"{total_validated_regions} validated regions, {total_vectors_count} motion vectors. "
            f"Results saved to {out_json_path}"
        )

        return results, summary
