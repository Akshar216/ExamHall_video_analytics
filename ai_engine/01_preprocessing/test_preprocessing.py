"""
Test and verification suite for 01_preprocessing stage.
Generates a mock CCTV video, executes frame extraction, verifies metadata and image integrity,
and validates resume capabilities.
"""

import json
import os
import shutil
import sys
from pathlib import Path

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# Also add 01_preprocessing folder to sys.path for direct component access
PREP_DIR = Path(__file__).resolve().parent
if str(PREP_DIR) not in sys.path:
    sys.path.insert(0, str(PREP_DIR))

import cv2
import numpy as np

from config import PreprocessingConfig
from frame_extractor import FrameExtractor, FrameMetadata
from video_preprocessor import VideoPreprocessor
from validate_images import validate_extracted_dataset


def create_synthetic_test_video(
    output_path: str,
    fps: float = 30.0,
    duration_sec: float = 2.0,
    width: int = 1280,
    height: int = 720,
) -> int:
    """Creates a synthetic test video with moving rectangles and text."""
    total_frames = int(fps * duration_sec)
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))

    for i in range(total_frames):
        # Create gradient background
        frame = np.zeros((height, width, 3), dtype=np.uint8)
        frame[:, :] = (i * 3 % 100, 120, 150)

        # Draw a moving rectangle representing a person/object
        x = int((i / total_frames) * (width - 200))
        y = 200
        cv2.rectangle(frame, (x, y), (x + 150, y + 250), (0, 255, 0), -1)
        cv2.putText(
            frame,
            f"Frame {i} | Time {i/fps:.2f}s",
            (50, 80),
            cv2.FONT_HERSHEY_SIMPLEX,
            1.2,
            (255, 255, 255),
            2,
        )
        out.write(frame)

    out.release()
    return total_frames


def run_tests():
    test_dir = Path("outputs/test_01_preprocessing")
    if test_dir.exists():
        shutil.rmtree(test_dir)
    test_dir.mkdir(parents=True, exist_ok=True)

    video_path = test_dir / "test_cctv_sample.mp4"
    print(f"[TEST 1] Creating synthetic test video: {video_path}")
    total_frames = create_synthetic_test_video(str(video_path), fps=30.0, duration_sec=2.0)
    assert video_path.exists(), "Test video failed to create"
    print(f"  -> Generated {total_frames} frames @ 30 FPS.")

    # 1. Test FrameExtractor info
    print("\n[TEST 2] Testing get_video_info()...")
    extractor = FrameExtractor()
    info = extractor.get_video_info(str(video_path))
    assert info["width"] == 1280, f"Expected 1280, got {info['width']}"
    assert info["height"] == 720, f"Expected 720, got {info['height']}"
    assert abs(info["fps"] - 30.0) < 0.1, f"Expected 30.0 fps, got {info['fps']}"
    print(f"  -> Video info retrieved successfully: {info['width']}x{info['height']} @ {info['fps']} FPS")

    # 2. Test extraction with target_fps=2.0
    print("\n[TEST 3] Testing VideoPreprocessor extraction @ 2.0 FPS...")
    config = PreprocessingConfig(
        target_fps=2.0,
        jpeg_quality=95,
        resume=True,
    )
    preprocessor = VideoPreprocessor(config=config)
    output_video_dir = test_dir / "extracted_output"
    frames, summary = preprocessor.process_video(
        video_path=video_path,
        output_dir=output_video_dir,
        video_id="test_exam_cctv",
    )

    # 30 fps video at 2 fps sampling = sample_interval 15 -> frames 0, 15, 30, 45 (4 frames)
    print(f"  -> Extracted {len(frames)} frames.")
    assert len(frames) == 4, f"Expected 4 frames, got {len(frames)}"
    assert summary["extracted_frames_count"] == 4
    assert summary["sample_interval"] == 15

    # 3. Test metadata structure
    print("\n[TEST 4] Validating frame_metadata.json structure...")
    metadata_file = output_video_dir / "frame_metadata.json"
    assert metadata_file.exists(), "frame_metadata.json does not exist"

    with open(metadata_file, "r", encoding="utf-8") as f:
        meta_records = json.load(f)

    assert len(meta_records) == 4
    expected_frame_numbers = [0, 15, 30, 45]
    for idx, rec in enumerate(meta_records):
        assert rec["video_id"] == "test_exam_cctv"
        assert rec["frame_number"] == expected_frame_numbers[idx], f"Expected {expected_frame_numbers[idx]}, got {rec['frame_number']}"
        assert abs(rec["timestamp"] - (expected_frame_numbers[idx] / 30.0)) < 0.05
        assert rec["width"] == 1280
        assert rec["height"] == 720
        frame_file = output_video_dir / rec["file"]
        assert frame_file.exists(), f"Frame image file missing: {frame_file}"

    print("  -> Metadata format and frame files strictly verified.")

    # 4. Test validate_images utility
    print("\n[TEST 5] Testing validate_extracted_dataset utility...")
    val_report = validate_extracted_dataset(str(output_video_dir))
    assert val_report["is_valid"] is True
    assert val_report["valid_frames"] == 4
    assert val_report["missing_frames"] == 0
    assert val_report["corrupt_frames"] == 0
    print("  -> Validation check passed (100% valid images and metadata).")

    # 5. Test Resume logic
    print("\n[TEST 6] Testing Resume capability (re-running preprocessor)...")
    frames_reused, summary_reused = preprocessor.process_video(
        video_path=video_path,
        output_dir=output_video_dir,
        video_id="test_exam_cctv",
    )
    assert len(frames_reused) == 4
    assert summary_reused["reused_cached_frames"] == 4
    assert summary_reused["newly_saved_frames"] == 0
    print("  -> Resume successfully skipped redundant extraction and loaded cached frames.")

    # 6. Test CLI execution
    print("\n[TEST 7] Testing CLI execution via python subprocess...")
    import subprocess
    cmd = [
        sys.executable,
        str(PREP_DIR / "video_preprocessor.py"),
        "--video", str(video_path),
        "--output", str(test_dir / "cli_output"),
        "--fps", "2.0",
        "--overwrite"
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    assert res.returncode == 0, f"CLI command failed: {res.stderr}"
    assert (test_dir / "cli_output" / "frame_metadata.json").exists()
    print("  -> CLI execution ran and generated valid outputs.")

    print("\n" + "=" * 55)
    print("ALL TESTS FOR 01_PREPROCESSING PASSED SUCCESSFULLY!")
    print("=" * 55 + "\n")


if __name__ == "__main__":
    run_tests()
