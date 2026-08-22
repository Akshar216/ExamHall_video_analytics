"""
Test and verification suite for 04_roi_generation stage.
Verifies ROI expansion, spatial clustering, image boundary clamping,
fallback full-frame behavior, and end-to-end pipeline execution from Stage 1 through Stage 4.
"""

import importlib
import json
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Tuple

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

STAGE4_DIR = Path(__file__).resolve().parent

import cv2
import numpy as np

# Dynamically import module with numeric prefix
cfg_mod = importlib.import_module("ai_engine.04_roi_generation.config")
ROIGenerationConfig = cfg_mod.ROIGenerationConfig

roi_mod = importlib.import_module("ai_engine.04_roi_generation.roi_generator")
ROIGenerator = roi_mod.ROIGenerator
ROIDefinition = roi_mod.ROIDefinition
FrameROIResult = roi_mod.FrameROIResult
cluster_nearby_boxes = roi_mod.cluster_nearby_boxes


def create_test_upstream_data(base_dir: Path) -> Tuple[Path, Path]:
    """Create test data for Stage 1 (frames) and Stage 3 (motion estimation)."""
    prep_dir = base_dir / "prep_stage"
    frames_dir = prep_dir / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)

    est_dir = base_dir / "estimation_stage"
    est_dir.mkdir(parents=True, exist_ok=True)

    w, h = 1280, 720
    prep_records = []
    est_records = []

    for i in range(3):
        frame = np.ones((h, w, 3), dtype=np.uint8) * 120
        rel_path = f"frames/frame_{i:06d}.jpg"
        cv2.imwrite(str(prep_dir / rel_path), frame)

        prep_records.append({
            "video_id": "test_exam_roi",
            "frame_number": i,
            "timestamp": round(i * 0.5, 3),
            "width": w,
            "height": h,
            "file": rel_path,
        })

        if i == 0:
            # Frame 0: Empty / stationary
            est_boxes = []
        elif i == 1:
            # Frame 1: Two nearby boxes that should cluster together (distance < 40px)
            est_boxes = [
                [200, 200, 300, 300],  # Box 1
                [320, 220, 420, 320],  # Box 2 (dx=20px from Box 1)
            ]
        else:
            # Frame 2: A box near the top-left edge to test boundary clamping [0, 0]
            est_boxes = [
                [5, 5, 100, 100],
            ]

        est_records.append({
            "frame_number": i,
            "timestamp": round(i * 0.5, 3),
            "motion_regions": est_boxes,
            "motion_vectors": [],
        })

    with open(prep_dir / "frame_metadata.json", "w", encoding="utf-8") as f:
        json.dump(prep_records, f, indent=2)

    with open(est_dir / "motion_estimation.json", "w", encoding="utf-8") as f:
        json.dump(est_records, f, indent=2)

    return prep_dir, est_dir


def run_tests():
    test_root = Path("outputs/test_04_roi_generation")
    if test_root.exists():
        shutil.rmtree(test_root)
    test_root.mkdir(parents=True, exist_ok=True)

    print("[TEST 1] Testing cluster_nearby_boxes()...")
    boxes = [
        [100, 100, 200, 200],
        [220, 100, 300, 200],  # Distance dx = 20px (<= 40px threshold)
        [600, 400, 700, 500],  # Far away box
    ]
    clustered = cluster_nearby_boxes(boxes, distance_threshold=40.0)
    assert len(clustered) == 2, f"Expected 2 clusters, got {len(clustered)}"
    assert clustered[0] == [100, 100, 300, 200] or clustered[1] == [100, 100, 300, 200]
    print("  -> Spatial clustering verified.")

    print("\n[TEST 2] Testing boundary clamping & padding...")
    generator = ROIGenerator(config=ROIGenerationConfig(padding_ratio=0.2, min_padding_px=20))
    # Box near boundary [5, 5, 50, 50] in 1280x720 frame
    padded = generator.expand_and_clamp_roi([5, 5, 50, 50], frame_width=1280, frame_height=720)
    assert padded[0] == 0, f"Expected x1 clamped to 0, got {padded[0]}"
    assert padded[1] == 0, f"Expected y1 clamped to 0, got {padded[1]}"
    assert padded[2] == 70  # 50 + 20
    assert padded[3] == 70  # 50 + 20
    print(f"  -> Clamping verified: [5, 5, 50, 50] -> {padded}")

    print("\n[TEST 3] Generating upstream test data & running ROIGenerator...")
    prep_dir, est_dir = create_test_upstream_data(test_root)
    output_roi_dir = test_root / "roi_output"

    results, summary = generator.process_pipeline_data(
        preprocessing_dir=prep_dir,
        motion_estimation_dir=est_dir,
        output_dir=output_roi_dir,
    )

    assert len(results) == 3
    assert (output_roi_dir / "roi_generation.json").exists()
    assert (output_roi_dir / "roi_summary.json").exists()

    # Frame 0: 0 ROIs (no fallback)
    assert len(results[0].rois) == 0
    # Frame 1: 1 merged and padded ROI
    assert len(results[1].rois) == 1
    roi_f1 = results[1].rois[0]
    assert roi_f1.area > 1200
    print(f"  -> Frame 1 Clustered ROI: {roi_f1.bbox} (Area: {roi_f1.area} px)")

    print("\n[TEST 4] Validating roi_generation.json schema...")
    with open(output_roi_dir / "roi_generation.json", "r", encoding="utf-8") as f:
        roi_data = json.load(f)

    assert len(roi_data) == 3
    for item in roi_data:
        assert "frame_number" in item
        assert "timestamp" in item
        assert "rois" in item
        for r in item["rois"]:
            assert "bbox" in r and "area" in r
            bx = r["bbox"]
            assert len(bx) == 4
            assert 0 <= bx[0] < bx[2] <= 1280
            assert 0 <= bx[1] < bx[3] <= 720
            assert (bx[2] - bx[0]) * (bx[3] - bx[1]) == r["area"]

    print("  -> roi_generation.json strictly conforms to schema.")

    print("\n[TEST 5] Testing full-frame fallback mode...")
    fb_config = ROIGenerationConfig(fallback_to_full_frame=True)
    fb_generator = ROIGenerator(config=fb_config)
    fb_results, _ = fb_generator.process_pipeline_data(
        preprocessing_dir=prep_dir,
        motion_estimation_dir=est_dir,
        output_dir=test_root / "roi_fallback_output",
    )
    # Frame 0 had no motion -> should receive [0, 0, 1280, 720]
    assert len(fb_results[0].rois) == 1
    assert fb_results[0].rois[0].bbox == [0, 0, 1280, 720]
    assert fb_results[0].rois[0].is_fallback is True
    print("  -> Full-frame fallback mode verified.")

    print("\n[TEST 6] Testing CLI execution via python subprocess...")
    cmd = [
        sys.executable,
        str(STAGE4_DIR / "roi_pipeline.py"),
        "--prep-dir", str(prep_dir),
        "--est-dir", str(est_dir),
        "--output", str(test_root / "cli_roi_output"),
        "--pad-ratio", "0.15",
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    assert res.returncode == 0, f"CLI command failed: {res.stderr}"
    assert (test_root / "cli_roi_output" / "roi_generation.json").exists()
    print("  -> CLI roi_pipeline executed successfully.")

    print("\n" + "=" * 55)
    print("ALL TESTS FOR 04_ROI_GENERATION PASSED SUCCESSFULLY!")
    print("=" * 55 + "\n")


if __name__ == "__main__":
    run_tests()
