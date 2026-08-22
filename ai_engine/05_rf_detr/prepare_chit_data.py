import json
import shutil
from pathlib import Path


SOURCE = Path(r"C:\my_project\ai_engine\data\new_chit_data")
OUTPUT = Path(r"C:\my_project\ai_engine\data\new_chit_training")

# Existing checkpoint class mapping
TARGET_CLASSES = {
    0: "person",
    1: "phone",
    2: "chit",
    3: "earphone",
    4: "smartwatch",
}

# New dataset -> existing model
CLASS_MAP = {
    "chits-hand-phone": 2,
    "chit": 2,
    "phone": 1,
}


def prepare_split(split):
    src_split = SOURCE / split
    out_split = OUTPUT / split

    out_split.mkdir(parents=True, exist_ok=True)

    annotation_file = src_split / "_annotations.coco.json"

    with open(annotation_file, "r") as f:
        coco = json.load(f)

    old_categories = {
        c["id"]: c["name"]
        for c in coco["categories"]
    }

    print(f"\n{split}:")
    print("Original classes:", old_categories)

    # Only keep annotations belonging to chit/phone
    allowed_annotations = []

    for ann in coco["annotations"]:
        old_name = old_categories.get(ann["category_id"])

        if old_name in CLASS_MAP:
            ann = ann.copy()
            ann["category_id"] = CLASS_MAP[old_name]
            allowed_annotations.append(ann)

    # Keep only images containing our target annotations
    image_ids = {ann["image_id"] for ann in allowed_annotations}

    images = [
        img for img in coco["images"]
        if img["id"] in image_ids
    ]

    # Copy images
    for img in images:
        src_img = src_split / img["file_name"]
        dst_img = out_split / img["file_name"]

        dst_img.parent.mkdir(parents=True, exist_ok=True)

        if src_img.exists():
            shutil.copy2(src_img, dst_img)

    new_coco = {
        "info": coco.get("info", {}),
        "licenses": coco.get("licenses", []),
        "images": images,
        "annotations": allowed_annotations,
        "categories": [
            {"id": 0, "name": "person", "supercategory": "object"},
            {"id": 1, "name": "phone", "supercategory": "object"},
            {"id": 2, "name": "chit", "supercategory": "object"},
            {"id": 3, "name": "earphone", "supercategory": "object"},
            {"id": 4, "name": "smartwatch", "supercategory": "object"},
        ],
    }

    with open(out_split / "_annotations.coco.json", "w") as f:
        json.dump(new_coco, f)

    print("Images:", len(images))
    print("Annotations:", len(allowed_annotations))


def main():
    if OUTPUT.exists():
        shutil.rmtree(OUTPUT)

    for split in ["train", "valid", "test"]:
        if (SOURCE / split).exists():
            prepare_split(split)

    print("\nDONE.")
    print("Prepared dataset:")
    print(OUTPUT)


if __name__ == "__main__":
    main()