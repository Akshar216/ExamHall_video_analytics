"""
Unified Scene Segmenter and Visual Analytics Renderer (Stage 8).
Composes a high-information HUD visual feed combining:
- Stage 2/3: Motion bounding boxes & optical flow vector arrows
- Stage 4: Candidate clustered ROIs (dashed yellow boxes)
- Stage 5: RF-DETR object detections
- Stage 6: SAM 2 translucent pixel instance segmentation masks & polygons
- Stage 7: Event Intelligence active incident banners & real-time risk meter
"""

import logging
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import cv2
import numpy as np

from .config import SegmentationConfig

logger = logging.getLogger(__name__)

CLASS_COLORS = {
    "person": (0, 220, 0),      # Green
    "phone": (0, 0, 255),      # Red
    "chit": (0, 140, 255),    # Orange
    "earphone": (255, 0, 255),  # Magenta
    "smartwatch": (0, 240, 255), # Yellow
}


class SceneSegmenter:
    """Renders composite visual analytics overlays for each frame."""

    def __init__(self, config: Optional[SegmentationConfig] = None):
        self.config = config or SegmentationConfig()

    def render_frame(
        self,
        base_frame_bgr: np.ndarray,
        frame_number: int,
        timestamp_sec: float,
        rois: Optional[List[List[int]]] = None,
        motion_vectors: Optional[List[Dict[str, Any]]] = None,
        sam2_detections: Optional[List[Dict[str, Any]]] = None,
        active_incidents: Optional[List[Dict[str, Any]]] = None,
        overall_risk_score: float = 0.0,
    ) -> np.ndarray:
        """Render multi-stage visual analytics overlays on top of a single frame."""
        canvas = base_frame_bgr.copy()
        h, w = canvas.shape[:2]

        # 1. Render Optical Flow Vectors (Stage 3)
        if self.config.render_motion_vectors and motion_vectors:
            for vec in motion_vectors:
                px = int(vec.get("x", 0))
                py = int(vec.get("y", 0))
                dx = int(vec.get("dx", 0) * 3.0)
                dy = int(vec.get("dy", 0) * 3.0)
                if 0 <= px < w and 0 <= py < h:
                    cv2.arrowedLine(
                        canvas,
                        (px, py),
                        (px + dx, py + dy),
                        (255, 255, 0),
                        1,
                        tipLength=0.35,
                    )

        # 2. Render Candidate ROIs (Stage 4)
        if self.config.render_rois and rois:
            for r_box in rois:
                rx1, ry1, rx2, ry2 = r_box
                cv2.rectangle(canvas, (rx1, ry1), (rx2, ry2), (0, 255, 255), 1, lineType=cv2.LINE_AA)
                cv2.putText(
                    canvas,
                    "CANDIDATE ROI",
                    (rx1, max(ry1 - 4, 12)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.38,
                    (0, 255, 255),
                    1,
                )

        # 3. Render SAM 2 Instance Segmentation Masks & Verified Bounding Boxes (Stage 6)
        if self.config.render_sam2_masks and sam2_detections:
            for det in sam2_detections:
                cname = det["class_name"]
                conf = det["confidence"]
                bx = det["bbox"]
                poly = det.get("mask_polygon", [])
                is_reclass = det.get("is_reclassified", False)
                orig_class = det.get("original_detr_class")

                color = CLASS_COLORS.get(cname, (255, 255, 255))

                # Draw filled polygon mask
                if poly and len(poly) >= 3:
                    pts = np.array(poly, dtype=np.int32).reshape((-1, 1, 2))
                    mask_overlay = canvas.copy()
                    cv2.fillPoly(mask_overlay, [pts], color)
                    cv2.addWeighted(
                        mask_overlay,
                        self.config.mask_alpha,
                        canvas,
                        1 - self.config.mask_alpha,
                        0,
                        canvas,
                    )
                    cv2.polylines(canvas, [pts], isClosed=True, color=(255, 255, 255), thickness=1)

                # Draw bounding box
                cv2.rectangle(canvas, (bx[0], bx[1]), (bx[2], bx[3]), color, 2)

                # Label text
                if is_reclass:
                    lbl = f"{cname.upper()} {conf*100:.0f}% (SAM2: was {orig_class})"
                    badge_color = (0, 0, 255)
                else:
                    lbl = f"{cname.upper()} {conf*100:.0f}%"
                    badge_color = color

                cv2.putText(
                    canvas,
                    lbl,
                    (bx[0], max(bx[1] - 8, 16)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.50,
                    badge_color,
                    2,
                )

        # 4. Render Top/Bottom HUD Banner (Stage 7 Event Intelligence HUD)
        if self.config.render_hud_banner:
            # Top HUD bar
            top_bar_h = 42
            overlay = canvas.copy()
            cv2.rectangle(overlay, (0, 0), (w, top_bar_h), (20, 20, 20), -1)
            cv2.addWeighted(overlay, 0.85, canvas, 0.15, 0, canvas)

            # HUD text
            time_txt = f"TIME: {timestamp_sec:6.2f}s | FRAME: #{frame_number:04d}"
            cv2.putText(
                canvas,
                time_txt,
                (16, 26),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55,
                (220, 220, 220),
                1,
                lineType=cv2.LINE_AA,
            )

            # Risk meter indicator
            risk_color = (0, 220, 0)
            if overall_risk_score >= 80.0:
                risk_color = (0, 0, 255)
            elif overall_risk_score >= 50.0:
                risk_color = (0, 165, 255)

            risk_txt = f"HALL RISK: {overall_risk_score:.0f}/100"
            cv2.putText(
                canvas,
                risk_txt,
                (w - 220, 26),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55,
                risk_color,
                2,
                lineType=cv2.LINE_AA,
            )

            # Active Incident Alert Banners
            if active_incidents:
                bottom_bar_h = 36
                bot_overlay = canvas.copy()
                cv2.rectangle(bot_overlay, (0, h - bottom_bar_h), (w, h), (0, 0, 180), -1)
                cv2.addWeighted(bot_overlay, 0.88, canvas, 0.12, 0, canvas)

                inc_desc = " | ".join([f"[{inc['severity']}] {inc['incident_type']}" for inc in active_incidents[:2]])
                cv2.putText(
                    canvas,
                    f"ACTIVE ALERT: {inc_desc}",
                    (16, h - 12),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.50,
                    (255, 255, 255),
                    2,
                    lineType=cv2.LINE_AA,
                )

        return canvas
