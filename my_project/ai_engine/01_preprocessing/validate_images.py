"""
Validation utility for extracted frames in 01_preprocessing stage.
Verifies image file readability, resolution consistency, and metadata sync.
"""

import argparse
import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Tuple

import cv2

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger("validate_images")


def validate_extracted_dataset(output_dir: str) -> Dict[str, Any]:
    """
    Validate that all frames listed in frame_metadata.json exist, are readable,
    and have consistent dimensions.
    """
    out_root = Path(output_dir)
    metadata_path = out_root / "frame_metadata.json"

    if not metadata_path.exists():
        raise FileNotFoundError(f"Metadata file missing: {metadata_path}")

    with open(metadata_path, "r", encoding="utf-8") as f:
        records = json.load(f)

    if not isinstance(records, list):
        raise ValueError(f"Expected frame_metadata.json to contain a list, found {type(records)}")

    logger.info(f"Checking {len(records)} frame records in {out_root}...")

    valid_count = 0
    corrupt_count = 0
    missing_count = 0
    dimension_mismatches = 0
    errors: List[str] = []

    for i, rec in enumerate(records):
        rel_file = rec.get("file")
        expected_w = rec.get("width")
        expected_h = rec.get("height")
        f_num = rec.get("frame_number")

        frame_path = out_root / rel_file

        if not frame_path.exists():
            missing_count += 1
            errors.append(f"Missing file: {frame_path}")
            continue

        img = cv2.imread(str(frame_path))
        if img is None:
            corrupt_count += 1
            errors.append(f"Corrupt / unreadable image: {frame_path}")
            continue

        actual_h, actual_w = img.shape[:2]
        if actual_w != expected_w or actual_h != expected_h:
            dimension_mismatches += 1
            errors.append(
                f"Dimension mismatch in frame {f_num} ({frame_path.name}): "
                f"Expected {expected_w}x{expected_h}, got {actual_w}x{actual_h}"
            )
            continue

        valid_count += 1

    report = {
        "output_dir": str(out_root.resolve()),
        "total_records": len(records),
        "valid_frames": valid_count,
        "missing_frames": missing_count,
        "corrupt_frames": corrupt_count,
        "dimension_mismatches": dimension_mismatches,
        "is_valid": (missing_count == 0 and corrupt_count == 0 and dimension_mismatches == 0),
        "errors": errors[:20],
    }

    logger.info(
        f"Validation Result: Valid: {valid_count}/{len(records)} | "
        f"Missing: {missing_count} | Corrupt: {corrupt_count} | Dimension Mismatches: {dimension_mismatches}"
    )

    return report


def main():
    parser = argparse.ArgumentParser(description="Validate extracted frame integrity.")
    parser.add_argument(
        "--output-dir",
        type=str,
        required=True,
        help="Path to the preprocessed video output directory containing frame_metadata.json.",
    )
    args = parser.parse_args()

    report = validate_extracted_dataset(args.output_dir)
    print("\n" + "=" * 50)
    print("VALIDATION SUMMARY:")
    for k, v in report.items():
        if k != "errors":
            print(f"  {k:22}: {v}")
    if report["errors"]:
        print(f"\nErrors (first {len(report['errors'])}):")
        for err in report["errors"]:
            print(f"  - {err}")
    print("=" * 50 + "\n")


if __name__ == "__main__":
    main()
