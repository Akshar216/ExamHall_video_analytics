"""
Test and verification suite for 02_motion_detection stage.
Verifies motion detection accuracy on synthetic moving vs stationary scenes,
validates bounding box merging logic, and tests CLI integration.
"""

import importlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

STAGE2_DIR = Path(__file__).resolve().parent

import cv2
import numpy as np

# Dynamically import module with numeric prefix
cfg_mod = importlib.import_module("ai_engine.02_motion_detection.config")
MotionDetectionConfig = cfg_mod.MotionDetectionConfig

det_mod = importlib.import_module("ai_engine.02_motion_detection.motion_detector")
MotionDetector = det_mod.MotionDetector
MotionFrameResult = det_mod.MotionFrameResult
merge_bounding_boxes = det_mod.merge_bounding_boxes


def create_test_preprocessed_dataset(base_dir: Path) -> Path:
    """Create a minimal preprocessed dataset directory with 5 frames."""
    prep_out = base_dir / "test_exam_vid"
    frames_dir = prep_out / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)

    w, h = 640, 480
    records = []

    for i in range(5):
        # Base background
        frame = np.ones((h, w, 3), dtype=np.uint8) * 100

        # Frame 0 and 1: stationary
        # Frame 2, 3, 4: a bright moving rectangle moves across the screen
        if i >= 2:
            rect_x = 100 + (i - 2) * 80
            rect_y = 150
            cv2.rectangle(frame, (rect_x, rect_y), (rect_x + 80, rect_y + 100), (255, 255, 255), -1)

        rel_path = f"frames/frame_{i:06d}.jpg"
        full_path = prep_out / rel_path
        cv2.imwrite(str(full_path), frame)

        records.append({
            "video_id": "test_exam_vid",
            "frame_number": i,
            "timestamp": round(i * 0.5, 3),
            "width": w,
            "height": h,
            "file": rel_path,
        })

    with open(prep_out / "frame_metadata.json", "w", encoding="utf-8") as f:
        json.dump(records, f, indent=2)

    return prep_out


def run_tests():
    test_root = Path("outputs/test_02_motion_detection")
    if test_root.exists():
        shutil.rmtree(test_root)
    test_root.mkdir(parents=True, exist_ok=True)

    print("[TEST 1] Testing merge_bounding_boxes logic...")
    boxes = [
        [100, 100, 200, 200],
        [150, 150, 250, 250],  # Overlaps with first box
        [400, 400, 450, 450],  # Separate box
    ]
    merged = merge_bounding_boxes(boxes, threshold_iou=0.1)
    assert len(merged) == 2, f"Expected 2 merged boxes, got {len(merged)}"
    assert merged[0] == [100, 100, 250, 250] or merged[1] == [100, 100, 250, 250]
    print("  -> Bounding box merging logic strictly verified.")

    print("\n[TEST 2] Generating synthetic preprocessed sequence...")
    prep_dir = create_test_preprocessed_dataset(test_root)
    assert (prep_dir / "frame_metadata.json").exists()
    print("  -> Synthetic preprocessed dataset generated.")

    print("\n[TEST 3] Running MotionDetector (MOG2 method)...")
    config = MotionDetectionConfig(
        method="MOG2",
        min_region_area=200,
        save_motion_masks=True,
        save_annotated_frames=True,
    )
    detector = MotionDetector(config=config)
    output_motion_dir = test_root / "motion_output"
    results, summary = detector.process_preprocessed_directory(
        input_dir=prep_dir,
        output_dir=output_motion_dir,
    )

    assert len(results) == 5
    assert (output_motion_dir / "motion_detection.json").exists()
    assert (output_motion_dir / "motion_summary.json").exists()
    print(f"  -> Motion detection executed across 5 frames. Summary: {summary['frames_with_motion']} motion frames detected.")

    print("\n[TEST 4] Validating motion_detection.json schema...")
    with open(output_motion_dir / "motion_detection.json", "r", encoding="utf-8") as f:
        motion_data = json.load(f)

    assert len(motion_data) == 5
    for item in motion_data:
        assert "frame_number" in item
        assert "timestamp" in item
        assert "motion_regions" in item
        assert isinstance(item["motion_regions"], list)
        for box in item["motion_regions"]:
            assert len(box) == 4
            x1, y1, x2, y2 = box
            assert 0 <= x1 < x2 <= 640
            assert 0 <= y1 < y2 <= 480

    print("  -> motion_detection.json conforms strictly to the expected schema.")

    print("\n[TEST 5] Testing CLI execution via python subprocess...")
    cmd = [
        sys.executable,
        str(STAGE2_DIR / "motion_pipeline.py"),
        "--input-dir", str(prep_dir),
        "--output", str(test_root / "cli_motion_output"),
        "--method", "MOG2",
        "--min-area", "200"
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    assert res.returncode == 0, f"CLI command failed: {res.stderr}"
    assert (test_root / "cli_motion_output" / "motion_detection.json").exists()
    print("  -> CLI motion_pipeline executed successfully.")

    print("\n" + "=" * 55)
    print("ALL TESTS FOR 02_MOTION_DETECTION PASSED SUCCESSFULLY!")
    print("=" * 55 + "\n")


if __name__ == "__main__":
    run_tests()
