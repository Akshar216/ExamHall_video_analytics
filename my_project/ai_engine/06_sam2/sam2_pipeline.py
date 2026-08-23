"""
SAM 2 Pipeline Runner (Stage 6).
Processes full video sequences from Stage 1 + Stage 5, performing prompt-guided instance
segmentation and pixel-by-pixel cross-verification for all candidate objects.
"""

import json
import logging
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import cv2

from .config import SAM2Config
from .sam2_segmenter import SAM2Segmenter

logger = logging.getLogger(__name__)


def run_sam2_stage(
    preprocessing_dir: Path,
    detr_dir: Path,
    output_dir: Path,
    video_id: str,
    config: Optional[SAM2Config] = None,
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """Execute Stage 6 SAM 2 Segmentation and Pixel Verification on a video directory."""
    cfg = config or SAM2Config()
    segmenter = SAM2Segmenter(config=cfg)

    meta_file = preprocessing_dir / "frame_metadata.json"
    det_file = detr_dir / "detections.json"

    if not meta_file.exists():
        raise FileNotFoundError(f"Missing preprocessing metadata: {meta_file}")
    if not det_file.exists():
        raise FileNotFoundError(f"Missing RF-DETR detections: {det_file}")

    with open(meta_file, "r", encoding="utf-8") as f:
        frames_meta = json.load(f)
    with open(det_file, "r", encoding="utf-8") as f:
        det_records = json.load(f)

    # Index detections by frame number
    dets_by_frame = {item["frame_number"]: item.get("detections", []) for item in det_records}

    output_dir.mkdir(parents=True, exist_ok=True)
    mask_img_dir = output_dir / "segmented_frames"
    if cfg.save_annotated_masks:
        mask_img_dir.mkdir(parents=True, exist_ok=True)

    start_time = time.time()
    results: List[Dict[str, Any]] = []
    total_reclassifications = 0
    reclassified_items: List[Dict[str, Any]] = []
    verified_class_counts: Dict[str, int] = {}

    logger.info(f"Stage 6 SAM 2: Segmenting and verifying pixels for video '{video_id}'...")

    for idx, rec in enumerate(frames_meta):
        f_num = rec["frame_number"]
        t_sec = rec["timestamp"]
        rel_file = rec["file"]
        img_path = preprocessing_dir / rel_file

        if not img_path.exists():
            continue

        raw_dets = dets_by_frame.get(f_num, [])
        if not raw_dets:
            results.append({
                "frame_number": f_num,
                "timestamp": round(t_sec, 3),
                "verified_detections": [],
            })
            continue

        frame_bgr = cv2.imread(str(img_path))
        if frame_bgr is None:
            continue

        verified_dets, annotated_frame = segmenter.process_frame_detections(frame_bgr, raw_dets)

        for d in verified_dets:
            cname = d["class_name"]
            verified_class_counts[cname] = verified_class_counts.get(cname, 0) + 1
            if d.get("is_reclassified", False):
                total_reclassifications += 1
                reclassified_items.append({
                    "frame_number": f_num,
                    "timestamp_sec": round(t_sec, 2),
                    "original_class": d["original_detr_class"],
                    "verified_class": d["class_name"],
                    "reason": d["reclassification_reason"],
                    "bbox": d["bbox"],
                })

        if cfg.save_annotated_masks and verified_dets:
            cv2.imwrite(str(mask_img_dir / f"sam2_{f_num:06d}.jpg"), annotated_frame)

        results.append({
            "frame_number": f_num,
            "timestamp": round(t_sec, 3),
            "verified_detections": verified_dets,
        })

    elapsed = time.time() - start_time
    proc_fps = len(frames_meta) / elapsed if elapsed > 0 else 0

    # Write output JSON files
    out_json = output_dir / "sam2_segmentation.json"
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    reclass_json = output_dir / "reclassifications.json"
    with open(reclass_json, "w", encoding="utf-8") as f:
        json.dump(reclassified_items, f, indent=2)

    summary = {
        "video_id": video_id,
        "total_frames_processed": len(frames_meta),
        "processing_time_sec": round(elapsed, 2),
        "processing_fps": round(proc_fps, 2),
        "total_reclassifications": total_reclassifications,
        "verified_class_counts": verified_class_counts,
        "output_json": str(out_json.resolve()),
        "reclassifications_json": str(reclass_json.resolve()),
        "output_images": str(mask_img_dir.resolve()) if cfg.save_annotated_masks else None,
    }

    with open(output_dir / "sam2_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    logger.info(
        f"Stage 6 SAM 2 complete: {total_reclassifications} objects cross-verified & reclassified."
    )
    return results, summary
