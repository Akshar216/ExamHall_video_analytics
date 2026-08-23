"""
Stage 8 Pipeline Runner: Unified Scene Segmentation & Composite Video Analytics.
Assembles frames from all previous stages (1 through 7) into annotated visual analytics
frames and encodes a composite MP4 video for visual verification.
"""

import json
import logging
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import cv2

from .config import SegmentationConfig
from .scene_segmenter import SceneSegmenter

logger = logging.getLogger(__name__)


def run_segmentation_stage(
    preprocessing_dir: Path,
    output_dir: Path,
    video_id: str,
    roi_dir: Optional[Path] = None,
    motion_dir: Optional[Path] = None,
    sam2_dir: Optional[Path] = None,
    event_dir: Optional[Path] = None,
    config: Optional[SegmentationConfig] = None,
) -> Tuple[List[str], Dict[str, Any]]:
    """Generate composite visual analytics frames and encode video."""
    cfg = config or SegmentationConfig()
    segmenter = SceneSegmenter(config=cfg)

    meta_file = preprocessing_dir / "frame_metadata.json"
    if not meta_file.exists():
        raise FileNotFoundError(f"Missing frame metadata: {meta_file}")

    with open(meta_file, "r", encoding="utf-8") as f:
        frame_records = json.load(f)

    # Optional Stage 4 ROIs
    rois_by_frame: Dict[int, List[List[int]]] = {}
    if roi_dir and (roi_dir / "roi_generation.json").exists():
        with open(roi_dir / "roi_generation.json", "r", encoding="utf-8") as f:
            for item in json.load(f):
                rois_by_frame[item["frame_number"]] = [r["bbox"] for r in item.get("rois", [])]

    # Optional Stage 3 Motion Vectors
    vectors_by_frame: Dict[int, List[Dict[str, Any]]] = {}
    if motion_dir and (motion_dir / "motion_estimation.json").exists():
        with open(motion_dir / "motion_estimation.json", "r", encoding="utf-8") as f:
            for item in json.load(f):
                vectors_by_frame[item["frame_number"]] = item.get("motion_vectors", [])

    # Optional Stage 6 SAM 2 Verified Detections
    sam2_by_frame: Dict[int, List[Dict[str, Any]]] = {}
    if sam2_dir and (sam2_dir / "sam2_segmentation.json").exists():
        with open(sam2_dir / "sam2_segmentation.json", "r", encoding="utf-8") as f:
            for item in json.load(f):
                sam2_by_frame[item["frame_number"]] = item.get("verified_detections", [])

    # Optional Stage 7 Event Intelligence Incidents
    incidents_list: List[Dict[str, Any]] = []
    overall_risk = 0.0
    if event_dir and (event_dir / "event_intelligence.json").exists():
        with open(event_dir / "event_intelligence.json", "r", encoding="utf-8") as f:
            incidents_list = json.load(f)
    if event_dir and (event_dir / "events_summary.json").exists():
        with open(event_dir / "events_summary.json", "r", encoding="utf-8") as f:
            s_data = json.load(f)
            overall_risk = s_data.get("overall_hall_integrity_risk_score", 0.0)

    output_dir.mkdir(parents=True, exist_ok=True)
    frames_out_dir = output_dir / "analytics_frames"
    if cfg.save_individual_frames:
        frames_out_dir.mkdir(parents=True, exist_ok=True)

    start_time = time.time()
    saved_frame_paths: List[str] = []

    # Video Writer
    video_writer = None
    video_path = output_dir / f"{video_id}_visual_analytics.mp4"

    logger.info(f"Stage 8 Visual Analytics: Rendering composite overlays for video '{video_id}'...")

    for idx, rec in enumerate(frame_records):
        f_num = rec["frame_number"]
        t_sec = rec["timestamp"]
        rel_file = rec["file"]
        img_path = preprocessing_dir / rel_file

        if not img_path.exists():
            continue

        base_frame = cv2.imread(str(img_path))
        if base_frame is None:
            continue

        # Find active incidents on this frame
        active_inc = [inc for inc in incidents_list if f_num in inc.get("evidence_frames", [])]

        rendered = segmenter.render_frame(
            base_frame_bgr=base_frame,
            frame_number=f_num,
            timestamp_sec=t_sec,
            rois=rois_by_frame.get(f_num, []),
            motion_vectors=vectors_by_frame.get(f_num, []),
            sam2_detections=sam2_by_frame.get(f_num, []),
            active_incidents=active_inc,
            overall_risk_score=overall_risk,
        )

        # Save image frame
        if cfg.save_individual_frames:
            out_img = frames_out_dir / f"analytics_{f_num:06d}.jpg"
            cv2.imwrite(str(out_img), rendered)
            saved_frame_paths.append(str(out_img))

        # Write to video
        if cfg.export_composite_video:
            if video_writer is None:
                h, w = rendered.shape[:2]
                fourcc = cv2.VideoWriter_fourcc(*"mp4v")
                video_writer = cv2.VideoWriter(str(video_path), fourcc, cfg.output_video_fps, (w, h))
            video_writer.write(rendered)

    if video_writer is not None:
        video_writer.release()

    elapsed = time.time() - start_time
    summary = {
        "video_id": video_id,
        "total_analytics_frames_rendered": len(saved_frame_paths),
        "processing_time_sec": round(elapsed, 2),
        "composite_video_path": str(video_path.resolve()) if cfg.export_composite_video else None,
        "analytics_frames_dir": str(frames_out_dir.resolve()) if cfg.save_individual_frames else None,
    }

    with open(output_dir / "segmentation_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    logger.info(
        f"Stage 8 Visual Analytics complete: Generated {len(saved_frame_paths)} composite frames and video: {video_path.name}"
    )
    return saved_frame_paths, summary
