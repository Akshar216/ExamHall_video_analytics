"""
Dataset Merger for RF-DETR Stage.
Merges 'Combined_with_chit_fixed' and 'New_data_set_with_chit.v1i.coco' into a unified COCO dataset.

Mapping Strategy:
  Combined_with_chit_fixed:
    0 (person)     -> 0: person
    1 (phone)      -> 1: phone
    2 (chit)       -> 2: chit
    3 (earphone)   -> 3: earphone
    4 (smartwatch) -> 4: smartwatch

  New_data_set_with_chit.v1i.coco:
    cheating-paper -> 2: chit
    phone          -> 1: phone
    chit           -> 2: chit
    chits-hand-phone -> 2: chit

Usage:
  python ai_engine/05_rf_detr/merge_datasets.py
  python ai_engine/05_rf_detr/merge_datasets.py --output ai_engine/data/combined_with_chit
"""

import argparse
import json
import os
import shutil
import sys
from pathlib import Path

# Resolve project root
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# Standard 5-Class Taxonomy
FINAL_CLASSES = [
    {"id": 0, "name": "person", "supercategory": "exam_hall"},
    {"id": 1, "name": "phone", "supercategory": "exam_hall"},
    {"id": 2, "name": "chit", "supercategory": "exam_hall"},
    {"id": 3, "name": "earphone", "supercategory": "exam_hall"},
    {"id": 4, "name": "smartwatch", "supercategory": "exam_hall"},
]

DATASET_A_CLASS_MAP = {
    "person": 0,
    "phone": 1,
    "chit": 2,
    "earphone": 3,
    "smartwatch": 4,
    0: 0,
    1: 1,
    2: 2,
    3: 3,
    4: 4,
}

DATASET_B_CLASS_MAP = {
    "cheating-paper": 2,
    "chit": 2,
    "chits-hand-phone": 2,
    "phone": 1,
}


def load_coco_json(json_path: Path) -> dict:
    with open(json_path, "r", encoding="utf-8") as f:
        return json.load(f)


def find_annotation_file(split_dir: Path) -> Path:
    candidates = [
        split_dir / "_annotations.coco.json",
        split_dir / "annotations.json",
    ]
    for c in candidates:
        if c.exists():
            return c
    found = list(split_dir.glob("*annotations*.json"))
    if found:
        return found[0]
    raise FileNotFoundError(f"No COCO annotation json found in {split_dir}")


def merge_split(
    split: str,
    dataset_a_dir: Path,
    dataset_b_dir: Path,
    output_dir: Path,
) -> dict:
    split_out = output_dir / split
    split_out.mkdir(parents=True, exist_ok=True)

    print(f"\n{'=' * 55}")
    print(f"PROCESSING SPLIT: {split.upper()}")
    print(f"{'=' * 55}")

    merged_images = []
    merged_annotations = []
    next_image_id = 1
    next_annotation_id = 1

    stats = {
        "dataset_a_images": 0,
        "dataset_a_annotations": 0,
        "dataset_b_images": 0,
        "dataset_b_annotations": 0,
        "class_counts": {c["name"]: 0 for c in FINAL_CLASSES},
    }

    # -------------------------------------------------------------
    # 1. PROCESS DATASET A (Combined_with_chit_fixed)
    # -------------------------------------------------------------
    split_a = dataset_a_dir / split
    if split_a.exists():
        ann_file_a = find_annotation_file(split_a)
        coco_a = load_coco_json(ann_file_a)
        cat_id_to_name_a = {c["id"]: c["name"].strip().lower() for c in coco_a.get("categories", [])}

        image_map_a = {}
        for img in coco_a.get("images", []):
            old_id = img["id"]
            orig_filename = Path(img["file_name"]).name
            new_filename = f"fixed_{orig_filename}"

            src_img = split_a / img["file_name"]
            if not src_img.exists():
                src_img = split_a / orig_filename
            if not src_img.exists():
                print(f"  [WARN] Missing image in Dataset A: {src_img}")
                continue

            dst_img = split_out / new_filename
            shutil.copy2(src_img, dst_img)

            new_img = dict(img)
            new_img["id"] = next_image_id
            new_img["file_name"] = new_filename
            merged_images.append(new_img)
            image_map_a[old_id] = next_image_id
            next_image_id += 1

        for ann in coco_a.get("annotations", []):
            if ann["image_id"] not in image_map_a:
                continue

            orig_cat = ann["category_id"]
            cat_name = cat_id_to_name_a.get(orig_cat, orig_cat)

            if cat_name in DATASET_A_CLASS_MAP:
                target_cat_id = DATASET_A_CLASS_MAP[cat_name]
            elif orig_cat in DATASET_A_CLASS_MAP:
                target_cat_id = DATASET_A_CLASS_MAP[orig_cat]
            else:
                continue

            new_ann = dict(ann)
            new_ann["id"] = next_annotation_id
            new_ann["image_id"] = image_map_a[ann["image_id"]]
            new_ann["category_id"] = target_cat_id
            merged_annotations.append(new_ann)
            next_annotation_id += 1

            cname = FINAL_CLASSES[target_cat_id]["name"]
            stats["class_counts"][cname] += 1
            stats["dataset_a_annotations"] += 1

        stats["dataset_a_images"] = len(image_map_a)
        print(f"Dataset A ({dataset_a_dir.name}): {stats['dataset_a_images']} images, {stats['dataset_a_annotations']} annotations")

    # -------------------------------------------------------------
    # 2. PROCESS DATASET B (New_data_set_with_chit.v1i.coco)
    # -------------------------------------------------------------
    split_b = dataset_b_dir / split
    if split_b.exists():
        ann_file_b = find_annotation_file(split_b)
        coco_b = load_coco_json(ann_file_b)
        cat_id_to_name_b = {c["id"]: c["name"].strip().lower() for c in coco_b.get("categories", [])}

        useful_anns_b = []
        for ann in coco_b.get("annotations", []):
            cat_name = cat_id_to_name_b.get(ann["category_id"], "").lower()
            if cat_name in DATASET_B_CLASS_MAP:
                target_cat_id = DATASET_B_CLASS_MAP[cat_name]
                new_ann = dict(ann)
                new_ann["category_id"] = target_cat_id
                useful_anns_b.append(new_ann)

        useful_image_ids_b = {ann["image_id"] for ann in useful_anns_b}
        image_map_b = {}

        for img in coco_b.get("images", []):
            old_id = img["id"]
            if old_id not in useful_image_ids_b:
                continue

            orig_filename = Path(img["file_name"]).name
            new_filename = f"newchit_{orig_filename}"

            src_img = split_b / img["file_name"]
            if not src_img.exists():
                src_img = split_b / orig_filename
            if not src_img.exists():
                print(f"  [WARN] Missing image in Dataset B: {src_img}")
                continue

            dst_img = split_out / new_filename
            shutil.copy2(src_img, dst_img)

            new_img = dict(img)
            new_img["id"] = next_image_id
            new_img["file_name"] = new_filename
            merged_images.append(new_img)
            image_map_b[old_id] = next_image_id
            next_image_id += 1

        for ann in useful_anns_b:
            if ann["image_id"] not in image_map_b:
                continue

            new_ann = dict(ann)
            new_ann["id"] = next_annotation_id
            new_ann["image_id"] = image_map_b[ann["image_id"]]
            merged_annotations.append(new_ann)
            next_annotation_id += 1

            target_cat_id = new_ann["category_id"]
            cname = FINAL_CLASSES[target_cat_id]["name"]
            stats["class_counts"][cname] += 1
            stats["dataset_b_annotations"] += 1

        stats["dataset_b_images"] = len(image_map_b)
        print(f"Dataset B ({dataset_b_dir.name}): {stats['dataset_b_images']} images, {stats['dataset_b_annotations']} annotations")

    # -------------------------------------------------------------
    # 3. WRITE MERGED COCO JSON
    # -------------------------------------------------------------
    final_coco = {
        "info": {
            "description": "Merged Combined_with_chit_fixed + New_data_set_with_chit COCO Dataset",
            "version": "1.0",
        },
        "licenses": [],
        "images": merged_images,
        "annotations": merged_annotations,
        "categories": FINAL_CLASSES,
    }

    out_json = split_out / "_annotations.coco.json"
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(final_coco, f, indent=2)

    stats["total_images"] = len(merged_images)
    stats["total_annotations"] = len(merged_annotations)
    print(f"\n[OK] Merged {split.upper()}: {stats['total_images']} total images | {stats['total_annotations']} total annotations")
    print(f"     Class breakdown: {stats['class_counts']}")
    print(f"     Saved to: {out_json}")

    return stats


def merge_datasets(
    dataset_a: Path,
    dataset_b: Path,
    output_dir: Path,
):
    print("=" * 65)
    print("COCO DATASET MERGER")
    print("=" * 65)
    print(f"Dataset A (Fixed) : {dataset_a}")
    print(f"Dataset B (New)   : {dataset_b}")
    print(f"Output Directory  : {output_dir}")
    print("=" * 65)

    if not dataset_a.exists():
        raise FileNotFoundError(f"Dataset A path does not exist: {dataset_a}")
    if not dataset_b.exists():
        raise FileNotFoundError(f"Dataset B path does not exist: {dataset_b}")

    if output_dir.exists():
        print(f"\nCleaning existing output directory: {output_dir}...")
        shutil.rmtree(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    total_summary = {}
    for split in ["train", "valid", "test"]:
        stats = merge_split(
            split=split,
            dataset_a_dir=dataset_a,
            dataset_b_dir=dataset_b,
            output_dir=output_dir,
        )
        total_summary[split] = stats

    print("\n" + "=" * 65)
    print("FINAL MERGE SUMMARY")
    print("=" * 65)
    total_imgs = sum(s["total_images"] for s in total_summary.values())
    total_anns = sum(s["total_annotations"] for s in total_summary.values())
    print(f"Total Combined Images      : {total_imgs}")
    print(f"Total Combined Annotations : {total_anns}")
    print("\nSplit Details:")
    for split, s in total_summary.items():
        print(f"  * {split.upper():<5} : {s['total_images']:>5} images | {s['total_annotations']:>6} annotations | {s['class_counts']}")
    print("=" * 65 + "\n")


def main():
    parser = argparse.ArgumentParser(description="Merge Combined_with_chit_fixed and New_data_set_with_chit datasets.")
    parser.add_argument(
        "--dataset-a",
        type=str,
        default=str(PROJECT_ROOT / "ai_engine" / "data" / "Combined_with_chit_fixed"),
        help="Path to Combined_with_chit_fixed dataset directory.",
    )
    parser.add_argument(
        "--dataset-b",
        type=str,
        default=str(PROJECT_ROOT / "ai_engine" / "data" / "New_data_set_with_chit.v1i.coco"),
        help="Path to New_data_set_with_chit dataset directory.",
    )
    parser.add_argument(
        "--output",
        type=str,
        default=str(PROJECT_ROOT / "ai_engine" / "data" / "combined_with_chit"),
        help="Output directory for merged dataset. Default: ai_engine/data/combined_with_chit.",
    )
    args = parser.parse_args()

    merge_datasets(
        dataset_a=Path(args.dataset_a),
        dataset_b=Path(args.dataset_b),
        output_dir=Path(args.output),
    )


if __name__ == "__main__":
    main()
