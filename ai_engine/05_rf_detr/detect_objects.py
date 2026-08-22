"""
Object Detection Module for 05_rf_detr stage.
Runs fine-tuned RF-DETR model on video frames or Stage 4 candidate ROIs to detect:
  0: person
  1: phone
  2: chit (cheat sheet)
  3: earphone
  4: smartwatch

Usage:
  python ai_engine/05_rf_detr/detect_objects.py --video-id test_1
  python ai_engine/05_rf_detr/detect_objects.py --video-id test_1 --threshold 0.20 --use-rois
"""

import argparse
import json
import logging
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# Auto-relaunch with .venv python if torch / cv2 is missing in current python
try:
    import cv2
    import numpy
    import torch
except ImportError:
    project_root = Path(__file__).resolve().parent.parent.parent
    venv_py = project_root / ".venv" / "Scripts" / "python.exe"
    if venv_py.exists() and Path(sys.executable).resolve() != venv_py.resolve():
        cmd = [str(venv_py)] + sys.argv
        sys.exit(subprocess.run(cmd).returncode)
    else:
        print("[ERROR] Required libraries missing in current Python.")
        sys.exit(1)

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# Class taxonomy
CLASS_NAMES = {
    0: "person",
    1: "phone",
    2: "chit",
    3: "earphone",
    4: "smartwatch",
}

CLASS_COLORS = {
    0: (0, 255, 0),      # Green for person
    1: (0, 0, 255),      # Red for phone
    2: (0, 140, 255),    # Orange for chit
    3: (255, 0, 255),    # Magenta for earphone
    4: (0, 255, 255),    # Yellow for smartwatch
}

DEFAULT_CHECKPOINT = (
    PROJECT_ROOT / "ai_engine" / "05_rf_detr" / "training_39_chit_only" / "checkpoint_best_ema.pth"
)


def setup_logging():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)-7s | %(message)s",
        datefmt="%H:%M:%S",
    )


def load_detector(checkpoint_path: Path, device: str = "auto"):
    import torch
    from rfdetr import RFDETRSmall

    if not checkpoint_path.exists():
        raise FileNotFoundError(f"Checkpoint not found at: {checkpoint_path}")

    if device == "auto":
        actual_device = "cuda" if torch.cuda.is_available() else "cpu"
    else:
        actual_device = device

    gpu_name = torch.cuda.get_device_name(0) if (actual_device == "cuda" and torch.cuda.is_available()) else "CPU"
    print(f"Loading RF-DETR model from: {checkpoint_path.name}")
    print(f"Inference Device: {actual_device.upper()} ({gpu_name})")

    model = RFDETRSmall(
        num_classes=5,
        patch_size=16,
        pretrain_weights=str(checkpoint_path.resolve()),
        device=actual_device,
        resolution=512,
    )
    print("[OK] RF-DETR model loaded successfully into memory.")
    return model


def detect_on_video(
    video_id: str,
    checkpoint: Path,
    threshold: float = 0.20,
    use_rois: bool = False,
    device: str = "auto",
    target_classes: Optional[List[str]] = None,
):
    prep_dir = PROJECT_ROOT / "outputs" / "01_preprocessing" / video_id
    meta_file = prep_dir / "frame_metadata.json"
    summary_file_s1 = prep_dir / "video_summary.json"

    if not meta_file.exists():
        print(f"[ERROR] Preprocessing metadata not found at: {meta_file}")
        print("Run run_pipeline.py first to extract frames.")
        sys.exit(1)

    with open(meta_file, "r", encoding="utf-8") as f:
        frame_records = json.load(f)

    orig_duration_sec = 0.0
    if summary_file_s1.exists():
        with open(summary_file_s1, "r", encoding="utf-8") as f:
            s1_info = json.load(f)
            orig_duration_sec = s1_info.get("duration_sec", 0.0)

    # Optional Stage 4 ROI metadata
    roi_data_by_frame: Dict[int, List[List[int]]] = {}
    if use_rois:
        roi_file = PROJECT_ROOT / "outputs" / "04_roi_generation" / video_id / "roi_generation.json"
        if roi_file.exists():
            with open(roi_file, "r", encoding="utf-8") as f:
                r_records = json.load(f)
            for item in r_records:
                boxes = [r["bbox"] for r in item.get("rois", [])]
                roi_data_by_frame[item["frame_number"]] = boxes

    out_dir = PROJECT_ROOT / "outputs" / "05_rf_detr" / video_id
    det_img_dir = out_dir / "detections"
    det_img_dir.mkdir(parents=True, exist_ok=True)

    model = load_detector(checkpoint, device=device)

    print("\n" + "=" * 65)
    print(f"RUNNING RF-DETR DETECTION FOR: '{video_id}'")
    print("=" * 65)
    print(f"Total Frames         : {len(frame_records)}")
    print(f"Confidence Threshold : {threshold:.2f}")
    print(f"Mode                 : {'ROI-Guided Localized Detection' if use_rois else 'Full-Frame Detection'}")
    print("=" * 65 + "\n")

    start_proc_time = time.time()
    detection_records = []
    class_counts = {name: 0 for name in CLASS_NAMES.values()}
    suspicious_alerts = []
    all_detections_timeline = []

    for idx, rec in enumerate(frame_records):
        f_num = rec["frame_number"]
        t_sec = rec["timestamp"]
        rel_file = rec["file"]
        full_img_path = prep_dir / rel_file

        if not full_img_path.exists():
            continue

        frame_bgr = cv2.imread(str(full_img_path))
        if frame_bgr is None:
            continue

        h, w = frame_bgr.shape[:2]
        frame_detections = []

        if use_rois and f_num in roi_data_by_frame and roi_data_by_frame[f_num]:
            # Crop each candidate ROI and detect at higher localized resolution
            for r_box in roi_data_by_frame[f_num]:
                rx1, ry1, rx2, ry2 = r_box
                crop = frame_bgr[ry1:ry2, rx1:rx2]
                if crop.size == 0 or crop.shape[0] < 10 or crop.shape[1] < 10:
                    continue

                res = model.predict(crop, threshold=threshold)
                if len(res) > 0:
                    boxes = res.xyxy
                    classes = res.class_id
                    scores = res.confidence

                    for b, cls_id, score in zip(boxes, classes, scores):
                        cls_name = CLASS_NAMES.get(int(cls_id), "unknown")
                        if target_classes and cls_name not in target_classes:
                            continue

                        # Remap coordinates from crop back to original full frame
                        gx1 = int(round(rx1 + b[0]))
                        gy1 = int(round(ry1 + b[1]))
                        gx2 = int(round(rx1 + b[2]))
                        gy2 = int(round(ry1 + b[3]))

                        gx1 = max(0, min(w, gx1))
                        gy1 = max(0, min(h, gy1))
                        gx2 = max(gx1 + 1, min(w, gx2))
                        gy2 = max(gy1 + 1, min(h, gy2))

                        frame_detections.append({
                            "class_id": int(cls_id),
                            "class_name": cls_name,
                            "confidence": round(float(score), 3),
                            "bbox": [gx1, gy1, gx2, gy2],
                        })
        else:
            # Full-frame detection
            res = model.predict(str(full_img_path), threshold=threshold)
            if len(res) > 0:
                boxes = res.xyxy
                classes = res.class_id
                scores = res.confidence

                for b, cls_id, score in zip(boxes, classes, scores):
                    cls_name = CLASS_NAMES.get(int(cls_id), "unknown")
                    if target_classes and cls_name not in target_classes:
                        continue

                    bx1 = int(round(b[0]))
                    by1 = int(round(b[1]))
                    bx2 = int(round(b[2]))
                    by2 = int(round(b[3]))

                    frame_detections.append({
                        "class_id": int(cls_id),
                        "class_name": cls_name,
                        "confidence": round(float(score), 3),
                        "bbox": [bx1, by1, bx2, by2],
                    })

        # Process detections for this frame
        if frame_detections:
            annotated_frame = frame_bgr.copy()
            for d in frame_detections:
                cid = d["class_id"]
                cname = d["class_name"]
                conf = d["confidence"]
                bx = d["bbox"]

                class_counts[cname] = class_counts.get(cname, 0) + 1

                all_detections_timeline.append({
                    "timestamp_sec": round(t_sec, 2),
                    "frame_number": f_num,
                    "class_name": cname,
                    "confidence": round(conf, 3),
                    "bbox": bx,
                })

                # Alert on cheating aids
                if cname in ["phone", "chit", "earphone", "smartwatch"]:
                    alert_msg = (
                        f"Timestamp {t_sec:6.2f}s (Frame {f_num:04d}) | "
                        f"Detected: {cname.upper():<10} | Conf: {conf*100:4.1f}% | Box: {bx}"
                    )
                    suspicious_alerts.append({
                        "timestamp_sec": round(t_sec, 2),
                        "frame_number": f_num,
                        "class_name": cname,
                        "confidence": round(conf, 3),
                        "bbox": bx,
                    })
                    print(f"  [ALERT] {alert_msg}")

                # Draw bounding box
                color = CLASS_COLORS.get(cid, (255, 255, 255))
                cv2.rectangle(annotated_frame, (bx[0], bx[1]), (bx[2], bx[3]), color, 2)
                label = f"{cname} {conf*100:.0f}%"
                cv2.putText(
                    annotated_frame,
                    label,
                    (bx[0], max(bx[1] - 6, 15)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.55,
                    color,
                    2,
                )

            # Save annotated frame image
            cv2.imwrite(str(det_img_dir / f"det_{f_num:06d}.jpg"), annotated_frame)

        if (idx + 1) % 30 == 0 or (idx + 1) == len(frame_records):
            print(f"  Progress: {idx+1}/{len(frame_records)} frames processed...")

        detection_records.append({
            "frame_number": f_num,
            "timestamp": t_sec,
            "detections": frame_detections,
        })

    proc_elapsed = time.time() - start_proc_time

    # Save JSON results
    out_json = out_dir / "detections.json"
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(detection_records, f, indent=2)

    # Save alerts list
    alerts_json = out_dir / "suspicious_alerts.json"
    with open(alerts_json, "w", encoding="utf-8") as f:
        json.dump(suspicious_alerts, f, indent=2)

    # Save full detection timeline
    timeline_json = out_dir / "detections_timeline.json"
    with open(timeline_json, "w", encoding="utf-8") as f:
        json.dump(all_detections_timeline, f, indent=2)

    # Summary
    summary = {
        "video_id": video_id,
        "original_video_duration_sec": orig_duration_sec,
        "total_frames_processed": len(frame_records),
        "processing_time_sec": round(proc_elapsed, 2),
        "processing_fps": round(len(frame_records) / proc_elapsed, 2) if proc_elapsed > 0 else 0,
        "confidence_threshold": threshold,
        "class_counts": class_counts,
        "total_suspicious_items_detected": sum(
            class_counts.get(k, 0) for k in ["phone", "chit", "earphone", "smartwatch"]
        ),
        "suspicious_events_count": len(suspicious_alerts),
        "output_json": str(out_json.resolve()),
        "output_alerts": str(alerts_json.resolve()),
        "output_timeline": str(timeline_json.resolve()),
        "output_images": str(det_img_dir.resolve()),
    }

    summary_file = out_dir / "detection_summary.json"
    with open(summary_file, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    print("\n" + "=" * 65)
    print("RF-DETR DETECTION SUMMARY")
    print("=" * 65)
    print(f"Original Video Duration    : {orig_duration_sec:.2f} seconds ({orig_duration_sec/60.0:.2f} min)")
    print(f"Total Processing Time      : {proc_elapsed:.2f} seconds ({len(frame_records)/proc_elapsed:.2f} FPS)")
    print(f"Total Frames Analyzed      : {len(frame_records)}")
    print("\nObjects Detected Breakdown:")
    for cname, count in class_counts.items():
        print(f"  * {cname:<12} : {count}")
    print(f"\nTotal Suspicious Detections : {summary['total_suspicious_items_detected']}")
    print(f"Results JSON               : {out_json}")
    print(f"Alerts Timeline JSON       : {alerts_json}")
    print(f"Annotated Detection Images : {det_img_dir}")
    print("=" * 65 + "\n")

    return summary


def main():
    parser = argparse.ArgumentParser(description="Run RF-DETR object detection.")
    parser.add_argument(
        "--video-id",
        type=str,
        default="test_1",
        help="Video ID to process (default: test_1).",
    )
    parser.add_argument(
        "--checkpoint",
        type=str,
        default=str(DEFAULT_CHECKPOINT),
        help="Path to fine-tuned .pth weights.",
    )
    parser.add_argument(
        "--threshold",
        type=float,
        default=0.20,
        help="Confidence threshold for predictions (default: 0.20).",
    )
    parser.add_argument(
        "--use-rois",
        action="store_true",
        help="Run localized detection inside Stage 4 candidate ROIs.",
    )
    parser.add_argument(
        "--device",
        type=str,
        default="auto",
        help="Inference device: 'cuda', 'cpu', or 'auto'.",
    )
    args = parser.parse_args()

    detect_on_video(
        video_id=args.video_id,
        checkpoint=Path(args.checkpoint),
        threshold=args.threshold,
        use_rois=args.use_rois,
        device=args.device,
    )


if __name__ == "__main__":
    main()
