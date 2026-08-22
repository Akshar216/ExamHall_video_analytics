"""
Test and verification suite for 03_motion_estimation stage.
Verifies optical flow vector computation, velocity direction verification (+x velocity for rightward movement),
static region pruning, and CLI pipeline integration.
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

STAGE3_DIR = Path(__file__).resolve().parent

import cv2
import numpy as np

# Dynamically import module with numeric prefix
cfg_mod = importlib.import_module("ai_engine.03_motion_estimation.config")
MotionEstimationConfig = cfg_mod.MotionEstimationConfig

est_mod = importlib.import_module("ai_engine.03_motion_estimation.motion_estimator")
MotionEstimator = est_mod.MotionEstimator
MotionEstimationResult = est_mod.MotionEstimationResult
MotionVector = est_mod.MotionVector


def create_test_pipeline_data(base_dir: Path) -> Tuple[Path, Path]:
    """Create test data for Stage 1 (frames) and Stage 2 (motion detection)."""
    prep_dir = base_dir / "prep_stage"
    frames_dir = prep_dir / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)

    motion_dir = base_dir / "motion_stage"
    motion_dir.mkdir(parents=True, exist_ok=True)

    w, h = 640, 480
    prep_records = []
    motion_records = []

    for i in range(4):
        frame = np.ones((h, w, 3), dtype=np.uint8) * 80

        # Create textured patch moving right by 20 pixels each frame
        x_pos = 100 + i * 20
        y_pos = 120
        # Draw high-contrast pattern so optical flow has strong gradient
        cv2.rectangle(frame, (x_pos, y_pos), (x_pos + 100, y_pos + 120), (220, 220, 220), -1)
        cv2.circle(frame, (x_pos + 50, y_pos + 60), 25, (30, 30, 30), -1)

        rel_path = f"frames/frame_{i:06d}.jpg"
        full_path = prep_dir / rel_path
        cv2.imwrite(str(full_path), frame)

        prep_records.append({
            "video_id": "test_exam_flow",
            "frame_number": i,
            "timestamp": round(i * 0.5, 3),
            "width": w,
            "height": h,
            "file": rel_path,
        })

        # Stage 2 motion box around the moving patch + 1 fake static box
        boxes = [[x_pos, y_pos, x_pos + 100, y_pos + 120]]
        if i >= 1:
            boxes.append([450, 300, 500, 350])  # Static box (no motion inside)

        motion_records.append({
            "frame_number": i,
            "timestamp": round(i * 0.5, 3),
            "motion_regions": boxes,
        })

    with open(prep_dir / "frame_metadata.json", "w", encoding="utf-8") as f:
        json.dump(prep_records, f, indent=2)

    with open(motion_dir / "motion_detection.json", "w", encoding="utf-8") as f:
        json.dump(motion_records, f, indent=2)

    return prep_dir, motion_dir


def run_tests():
    test_root = Path("outputs/test_03_motion_estimation")
    if test_root.exists():
        shutil.rmtree(test_root)
    test_root.mkdir(parents=True, exist_ok=True)

    print("[TEST 1] Generating test frames and Stage 2 motion metadata...")
    prep_dir, motion_dir = create_test_pipeline_data(test_root)
    assert (prep_dir / "frame_metadata.json").exists()
    assert (motion_dir / "motion_detection.json").exists()
    print("  -> Pipeline test data generated.")

    print("\n[TEST 2] Running MotionEstimator (DIS Optical Flow)...")
    config = MotionEstimationConfig(
        method="DIS",
        min_magnitude_threshold=0.5,
        vector_grid_step=16,
        filter_static_regions=True,
        min_active_pixel_ratio=0.05,
    )
    estimator = MotionEstimator(config=config)
    output_est_dir = test_root / "estimation_output"

    results, summary = estimator.process_sequence(
        preprocessing_dir=prep_dir,
        motion_detection_dir=motion_dir,
        output_dir=output_est_dir,
    )

    assert len(results) == 4
    assert (output_est_dir / "motion_estimation.json").exists()
    assert (output_est_dir / "motion_estimation_summary.json").exists()
    print(f"  -> Processed 4 frames. Extracted {summary['total_motion_vectors_extracted']} vectors.")

    print("\n[TEST 3] Validating directional motion vectors and static box pruning...")
    # Frames 1, 2, 3 have rightward motion: check that vx is positive and dominant
    frame_1_result = results[1]
    vectors = frame_1_result.motion_vectors
    assert len(vectors) > 0, "Expected motion vectors for frame 1"
    mean_vx = np.mean([v["vx"] for v in vectors])
    print(f"  -> Mean Vx in moving region: {mean_vx:.2f} px/frame (Expected > 0 for rightward movement)")
    assert mean_vx > 0, f"Expected positive Vx, got {mean_vx}"

    # Check that static box [450, 300, 500, 350] was pruned by filter_static_regions
    for box in frame_1_result.motion_regions:
        assert box != [450, 300, 500, 350], "Static region should have been pruned by optical flow filter"
    print("  -> Spurious static region successfully pruned.")

    print("\n[TEST 4] Validating motion_estimation.json schema...")
    with open(output_est_dir / "motion_estimation.json", "r", encoding="utf-8") as f:
        data = json.load(f)

    assert len(data) == 4
    for item in data:
        assert "frame_number" in item
        assert "timestamp" in item
        assert "motion_regions" in item
        assert "motion_vectors" in item
        for v in item["motion_vectors"]:
            assert "x" in v and "y" in v and "vx" in v and "vy" in v and "magnitude" in v and "angle_deg" in v

    print("  -> motion_estimation.json conforms strictly to expected schema.")

    print("\n[TEST 5] Testing CLI execution via python subprocess...")
    cmd = [
        sys.executable,
        str(STAGE3_DIR / "estimation_pipeline.py"),
        "--prep-dir", str(prep_dir),
        "--motion-dir", str(motion_dir),
        "--output", str(test_root / "cli_est_output"),
        "--method", "DIS",
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    assert res.returncode == 0, f"CLI command failed: {res.stderr}"
    assert (test_root / "cli_est_output" / "motion_estimation.json").exists()
    print("  -> CLI estimation_pipeline executed successfully.")

    print("\n" + "=" * 55)
    print("ALL TESTS FOR 03_MOTION_ESTIMATION PASSED SUCCESSFULLY!")
    print("=" * 55 + "\n")


if __name__ == "__main__":
    run_tests()
