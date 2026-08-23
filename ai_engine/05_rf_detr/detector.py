"""
RF-DETR Object Detector Module (Stage 5).
Runs fine-tuned RF-DETR model on video frames or Stage 4 candidate ROIs to detect:
  0: person
  1: phone
  2: chit (cheat sheet)
  3: earphone
  4: smartwatch
"""

import json
import logging
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

import cv2
import numpy as np

try:
    import torch
    from rfdetr import RFDETRSmall
    HAS_RFDETR = True
except ImportError:
    HAS_RFDETR = False

from .config import RFDetrConfig

logger = logging.getLogger(__name__)

CLASS_NAMES: Dict[int, str] = {
    0: "person",
    1: "phone",
    2: "chit",
    3: "earphone",
    4: "smartwatch",
}

CLASS_COLORS: Dict[int, Tuple[int, int, int]] = {
    0: (0, 220, 0),      # Green for person
    1: (0, 0, 255),      # Red for phone
    2: (0, 140, 255),    # Orange for chit
    3: (255, 0, 255),    # Magenta for earphone
    4: (0, 240, 255),    # Yellow for smartwatch
}


class RFDetrDetector:
    """RF-DETR Object Detector with ROI-guided cropping and full-frame fallback."""

    def __init__(self, config: Optional[RFDetrConfig] = None, project_root: Optional[Path] = None):
        self.config = config or RFDetrConfig()
        self.project_root = project_root or Path(__file__).resolve().parent.parent.parent
        self.checkpoint_path = self.config.get_resolved_checkpoint(self.project_root)
        self.model = None
        self._load_model()

    def _load_model(self) -> None:
        """Load RF-DETR model weights into memory."""
        if not HAS_RFDETR:
            logger.warning("rfdetr or torch not imported; detector will operate in mock fallback mode.")
            return

        if self.config.device == "auto":
            device = "cuda" if torch.cuda.is_available() else "cpu"
        else:
            device = self.config.device

        logger.info(f"Loading RF-DETR model from checkpoint: {self.checkpoint_path.name} on {device.upper()}")
        self.model = RFDETRSmall(
            num_classes=self.config.num_classes,
            patch_size=self.config.patch_size,
            pretrain_weights=str(self.checkpoint_path),
            device=device,
            resolution=self.config.resolution,
        )
        logger.info("[OK] RF-DETR model loaded successfully.")

    def detect_frame(
        self,
        frame_bgr: np.ndarray,
        rois: Optional[List[List[int]]] = None,
        threshold: Optional[float] = None,
    ) -> List[Dict[str, Any]]:
        """Run detection on a single frame, optionally using Stage 4 candidate ROIs."""
        conf_thresh = threshold if threshold is not None else self.config.confidence_threshold
        h, w = frame_bgr.shape[:2]
        detections: List[Dict[str, Any]] = []

        if self.model is None:
            return detections

        if self.config.use_rois and rois and len(rois) > 0:
            for r_box in rois:
                rx1, ry1, rx2, ry2 = r_box
                rx1 = max(0, min(w - 1, rx1))
                ry1 = max(0, min(h - 1, ry1))
                rx2 = max(rx1 + 1, min(w, rx2))
                ry2 = max(ry1 + 1, min(h, ry2))

                crop = frame_bgr[ry1:ry2, rx1:rx2]
                if crop.size == 0 or crop.shape[0] < 12 or crop.shape[1] < 12:
                    continue

                try:
                    res = self.model.predict(crop, threshold=conf_thresh)
                except Exception as e:
                    logger.debug(f"Crop prediction failed: {e}")
                    continue

                if len(res) > 0:
                    boxes = res.xyxy
                    classes = res.class_id
                    scores = res.confidence

                    for b, cls_id, score in zip(boxes, classes, scores):
                        cls_name = CLASS_NAMES.get(int(cls_id), f"class_{cls_id}")
                        if self.config.target_classes and cls_name not in self.config.target_classes:
                            continue

                        gx1 = int(round(rx1 + b[0]))
                        gy1 = int(round(ry1 + b[1]))
                        gx2 = int(round(rx1 + b[2]))
                        gy2 = int(round(ry1 + b[3]))

                        gx1 = max(0, min(w, gx1))
                        gy1 = max(0, min(h, gy1))
                        gx2 = max(gx1 + 1, min(w, gx2))
                        gy2 = max(gy1 + 1, min(h, gy2))

                        detections.append({
                            "class_id": int(cls_id),
                            "class_name": cls_name,
                            "confidence": round(float(score), 4),
                            "bbox": [gx1, gy1, gx2, gy2],
                            "source_roi": r_box,
                        })
        else:
            # Full frame inference
            try:
                res = self.model.predict(frame_bgr, threshold=conf_thresh)
            except Exception as e:
                logger.error(f"Full-frame prediction failed: {e}")
                return detections

            if len(res) > 0:
                boxes = res.xyxy
                classes = res.class_id
                scores = res.confidence

                for b, cls_id, score in zip(boxes, classes, scores):
                    cls_name = CLASS_NAMES.get(int(cls_id), f"class_{cls_id}")
                    if self.config.target_classes and cls_name not in self.config.target_classes:
                        continue

                    bx1 = max(0, min(w, int(round(b[0]))))
                    by1 = max(0, min(h, int(round(b[1]))))
                    bx2 = max(bx1 + 1, min(w, int(round(b[2]))))
                    by2 = max(by1 + 1, min(h, int(round(b[3]))))

                    detections.append({
                        "class_id": int(cls_id),
                        "class_name": cls_name,
                        "confidence": round(float(score), 4),
                        "bbox": [bx1, by1, bx2, by2],
                        "source_roi": None,
                    })

        return detections

    def process_sequence(
        self,
        preprocessing_dir: Path,
        roi_dir: Optional[Path],
        output_dir: Path,
        video_id: str,
    ) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
        """Process an entire preprocessed frame sequence with Stage 4 ROIs."""
        meta_file = preprocessing_dir / "frame_metadata.json"
        if not meta_file.exists():
            raise FileNotFoundError(f"Frame metadata not found: {meta_file}")

        with open(meta_file, "r", encoding="utf-8") as f:
            frame_records = json.load(f)

        # Load Stage 4 ROIs if available
        rois_by_frame: Dict[int, List[List[int]]] = {}
        if roi_dir and (roi_dir / "roi_generation.json").exists():
            with open(roi_dir / "roi_generation.json", "r", encoding="utf-8") as f:
                r_records = json.load(f)
            for item in r_records:
                boxes = [r["bbox"] for r in item.get("rois", [])]
                rois_by_frame[item["frame_number"]] = boxes

        output_dir.mkdir(parents=True, exist_ok=True)
        det_img_dir = output_dir / "detections"
        if self.config.save_annotated_detections:
            det_img_dir.mkdir(parents=True, exist_ok=True)

        start_time = time.time()
        results: List[Dict[str, Any]] = []
        class_counts = {name: 0 for name in CLASS_NAMES.values()}
        suspicious_alerts: List[Dict[str, Any]] = []

        logger.info(f"Stage 5 RF-DETR: Processing {len(frame_records)} frames for video '{video_id}'...")

        for idx, rec in enumerate(frame_records):
            f_num = rec["frame_number"]
            t_sec = rec["timestamp"]
            rel_file = rec["file"]
            img_path = preprocessing_dir / rel_file

            if not img_path.exists():
                continue

            frame_bgr = cv2.imread(str(img_path))
            if frame_bgr is None:
                continue

            frame_rois = rois_by_frame.get(f_num, [])
            detections = self.detect_frame(frame_bgr, rois=frame_rois)

            if detections and self.config.save_annotated_detections:
                annotated = frame_bgr.copy()
                for d in detections:
                    cid = d["class_id"]
                    cname = d["class_name"]
                    conf = d["confidence"]
                    bx = d["bbox"]

                    class_counts[cname] = class_counts.get(cname, 0) + 1

                    if cname in ["phone", "chit", "earphone", "smartwatch"]:
                        suspicious_alerts.append({
                            "timestamp_sec": round(t_sec, 2),
                            "frame_number": f_num,
                            "class_name": cname,
                            "confidence": conf,
                            "bbox": bx,
                        })

                    color = CLASS_COLORS.get(cid, (255, 255, 255))
                    cv2.rectangle(annotated, (bx[0], bx[1]), (bx[2], bx[3]), color, 2)
                    label = f"{cname} {conf*100:.0f}%"
                    cv2.putText(
                        annotated,
                        label,
                        (bx[0], max(bx[1] - 6, 16)),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.55,
                        color,
                        2,
                    )
                cv2.imwrite(str(det_img_dir / f"det_{f_num:06d}.jpg"), annotated)

            results.append({
                "frame_number": f_num,
                "timestamp": round(t_sec, 3),
                "detections": detections,
            })

        elapsed = time.time() - start_time
        fps_proc = len(frame_records) / elapsed if elapsed > 0 else 0

        # Write output JSONs
        out_json = output_dir / "detections.json"
        with open(out_json, "w", encoding="utf-8") as f:
            json.dump(results, f, indent=2)

        alerts_json = output_dir / "suspicious_alerts.json"
        with open(alerts_json, "w", encoding="utf-8") as f:
            json.dump(suspicious_alerts, f, indent=2)

        summary = {
            "video_id": video_id,
            "checkpoint_used": self.checkpoint_path.name,
            "total_frames_processed": len(frame_records),
            "processing_time_sec": round(elapsed, 2),
            "processing_fps": round(fps_proc, 2),
            "confidence_threshold": self.config.confidence_threshold,
            "class_counts": class_counts,
            "total_suspicious_items_detected": sum(
                class_counts.get(k, 0) for k in ["phone", "chit", "earphone", "smartwatch"]
            ),
            "output_json": str(out_json.resolve()),
            "output_alerts": str(alerts_json.resolve()),
            "output_images": str(det_img_dir.resolve()) if self.config.save_annotated_detections else None,
        }

        with open(output_dir / "detection_summary.json", "w", encoding="utf-8") as f:
            json.dump(summary, f, indent=2)

        logger.info(
            f"Stage 5 RF-DETR completed: {summary['total_suspicious_items_detected']} suspicious items detected."
        )
        return results, summary
