import json
import shutil
from pathlib import Path


# ============================================================
# DATASET PATHS
# ============================================================

OLD_DATASET = Path(
    r"C:\my_project\ai_engine\data\combined_exam_final"
)

NEW_DATASET = Path(
    r"C:\my_project\ai_engine\data\new_chit_data"
)

OUTPUT = Path(
    r"C:\my_project\ai_engine\data\combined_with_chit"
)


# ============================================================
# FINAL 5 CLASSES USED BY YOUR MODEL
# ============================================================

FINAL_CLASSES = [
    {"id": 0, "name": "person", "supercategory": "exam_hall"},
    {"id": 1, "name": "phone", "supercategory": "exam_hall"},
    {"id": 2, "name": "chit", "supercategory": "exam_hall"},
    {"id": 3, "name": "earphone", "supercategory": "exam_hall"},
    {"id": 4, "name": "smartwatch", "supercategory": "exam_hall"},
]


# ============================================================
# OLD DATASET MAPPING
#
# OLD:
# 1 = person
# 2 = phone
# 3 = chit
# 4 = earphone
# 5 = smartwatch
#
# MODEL:
# 0 = person
# 1 = phone
# 2 = chit
# 3 = earphone
# 4 = smartwatch
# ============================================================

OLD_CLASS_MAP = {
    "person": 0,
    "phone": 1,
    "chit": 2,
    "earphone": 3,
    "smartwatch": 4,
}


# ============================================================
# NEW CHIT DATASET MAPPING
#
# New dataset:
# chits-hand-phone -> chit
# chit             -> chit
# phone            -> phone
#
# These are ignored:
# hand
# peeking
# supplement-passing
# ============================================================

NEW_CLASS_MAP = {
    "chits-hand-phone": 2,
    "chit": 2,
    "phone": 1,
}


def load_coco(path):

    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def process_split(split):

    old_dir = OLD_DATASET / split
    new_dir = NEW_DATASET / split
    out_dir = OUTPUT / split

    out_dir.mkdir(parents=True, exist_ok=True)

    print("\n========================================")
    print(f"PROCESSING {split.upper()}")
    print("========================================")

    final_images = []
    final_annotations = []

    next_image_id = 1
    next_annotation_id = 1

    # ========================================================
    # OLD DATASET
    # ========================================================

    old_json = old_dir / "_annotations.coco.json"

    if not old_json.exists():
        raise FileNotFoundError(
            f"\nOLD annotation file not found:\n{old_json}"
        )

    old_coco = load_coco(old_json)

    old_categories = {
        c["id"]: c["name"].strip().lower()
        for c in old_coco["categories"]
    }

    print("\nOLD categories:")
    print(old_categories)

    old_image_map = {}

    # Copy old images
    for image in old_coco["images"]:

        old_id = image["id"]

        new_id = next_image_id
        next_image_id += 1

        filename = Path(image["file_name"]).name
        new_filename = f"old_{filename}"

        src = old_dir / image["file_name"]
        dst = out_dir / new_filename

        if not src.exists():
            print("WARNING: missing old image:", src)
            continue

        shutil.copy2(src, dst)

        new_image = image.copy()
        new_image["id"] = new_id
        new_image["file_name"] = new_filename

        final_images.append(new_image)

        old_image_map[old_id] = new_id

    # Convert old annotations
    old_annotations_added = 0

    for ann in old_coco["annotations"]:

        old_category_id = ann["category_id"]

        class_name = old_categories.get(old_category_id)

        if class_name not in OLD_CLASS_MAP:
            print(
                "WARNING: unknown OLD class:",
                old_category_id,
                class_name
            )
            continue

        if ann["image_id"] not in old_image_map:
            continue

        new_ann = ann.copy()

        new_ann["id"] = next_annotation_id
        next_annotation_id += 1

        new_ann["image_id"] = old_image_map[
            ann["image_id"]
        ]

        # Convert 1-5 -> 0-4
        new_ann["category_id"] = OLD_CLASS_MAP[
            class_name
        ]

        final_annotations.append(new_ann)

        old_annotations_added += 1

    print(
        f"\nOLD DATASET:"
        f"\n  Images: {len(old_image_map)}"
        f"\n  Annotations: {old_annotations_added}"
    )

    # ========================================================
    # NEW CHIT DATASET
    # ========================================================

    if new_dir.exists():

        new_json = new_dir / "_annotations.coco.json"

        if not new_json.exists():

            raise FileNotFoundError(
                f"\nNEW annotation file not found:\n{new_json}"
            )

        new_coco = load_coco(new_json)

        new_categories = {
            c["id"]: c["name"].strip().lower()
            for c in new_coco["categories"]
        }

        print("\nNEW CHIT categories:")
        print(new_categories)

        useful_annotations = []

        for ann in new_coco["annotations"]:

            class_name = new_categories.get(
                ann["category_id"]
            )

            if class_name in NEW_CLASS_MAP:

                new_ann = ann.copy()

                new_ann["category_id"] = NEW_CLASS_MAP[
                    class_name
                ]

                useful_annotations.append(new_ann)

        useful_image_ids = {
            ann["image_id"]
            for ann in useful_annotations
        }

        new_image_map = {}

        # Copy new images
        for image in new_coco["images"]:

            if image["id"] not in useful_image_ids:
                continue

            old_id = image["id"]

            new_id = next_image_id
            next_image_id += 1

            filename = Path(image["file_name"]).name
            new_filename = f"new_chit_{filename}"

            src = new_dir / image["file_name"]
            dst = out_dir / new_filename

            if not src.exists():
                print("WARNING: missing new image:", src)
                continue

            shutil.copy2(src, dst)

            new_image = image.copy()

            new_image["id"] = new_id
            new_image["file_name"] = new_filename

            final_images.append(new_image)

            new_image_map[old_id] = new_id

        # Add new annotations
        new_annotations_added = 0

        for ann in useful_annotations:

            if ann["image_id"] not in new_image_map:
                continue

            new_ann = ann.copy()

            new_ann["id"] = next_annotation_id
            next_annotation_id += 1

            new_ann["image_id"] = new_image_map[
                ann["image_id"]
            ]

            final_annotations.append(new_ann)

            new_annotations_added += 1

        print(
            f"\nNEW CHIT DATA:"
            f"\n  Images: {len(new_image_map)}"
            f"\n  Annotations: {new_annotations_added}"
        )

    else:

        print(
            "\nWARNING: NEW dataset split does not exist:"
        )
        print(new_dir)

    # ========================================================
    # VERIFY FINAL CATEGORY IDS
    # ========================================================

    category_ids = sorted(
        set(
            ann["category_id"]
            for ann in final_annotations
        )
    )

    print("\nFINAL CATEGORY IDS:", category_ids)

    if not all(
        category_id in [0, 1, 2, 3, 4]
        for category_id in category_ids
    ):
        raise ValueError(
            f"INVALID CATEGORY IDS: {category_ids}"
        )

    # ========================================================
    # SAVE FINAL COCO
    # ========================================================

    final_coco = {
        "info": {
            "description":
            "Original combined dataset + new chit data"
        },
        "licenses": [],
        "images": final_images,
        "annotations": final_annotations,
        "categories": FINAL_CLASSES,
    }

    output_json = out_dir / "_annotations.coco.json"

    with open(
        output_json,
        "w",
        encoding="utf-8"
    ) as f:
        json.dump(
            final_coco,
            f,
            indent=2
        )

    print(
        f"\nFINAL {split.upper()}:"
        f"\n  Images: {len(final_images)}"
        f"\n  Annotations: {len(final_annotations)}"
        f"\n  Category IDs: {category_ids}"
    )


def main():

    # Remove previous incorrect merged dataset
    if OUTPUT.exists():
        print("\nRemoving old merged dataset...")
        shutil.rmtree(OUTPUT)

    print("\n========================================")
    print("MERGING OLD + NEW CHIT DATA")
    print("========================================")

    print("\nOLD:")
    print(OLD_DATASET)

    print("\nNEW:")
    print(NEW_DATASET)

    print("\nOUTPUT:")
    print(OUTPUT)

    for split in ["train", "valid", "test"]:
        process_split(split)

    print("\n========================================")
    print("MERGE COMPLETE")
    print("========================================")

    print("\nFinal dataset:")
    print(OUTPUT)

    print("\nFinal classes:")

    for c in FINAL_CLASSES:
        print(
            f"  {c['id']} -> {c['name']}"
        )


if __name__ == "__main__":
    main()