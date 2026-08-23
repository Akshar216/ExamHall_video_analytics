import json
import shutil
from pathlib import Path

SOURCE = Path(
    r"C:\my_project\ai_engine\data\combined_with_chit"
)

OUTPUT = Path(
    r"C:\my_project\ai_engine\data\combined_with_chit_fixed"
)

FINAL_CLASSES = [
    {"id": 0, "name": "person"},
    {"id": 1, "name": "phone"},
    {"id": 2, "name": "chit"},
    {"id": 3, "name": "earphone"},
    {"id": 4, "name": "smartwatch"},
]

NAME_TO_ID = {
    "person": 0,
    "phone": 1,
    "chit": 2,
    "earphone": 3,
    "smartwatch": 4,
}


def process_split(split):

    src = SOURCE / split
    dst = OUTPUT / split

    dst.mkdir(parents=True, exist_ok=True)

    coco_path = src / "_annotations.coco.json"

    with open(coco_path, "r", encoding="utf-8") as f:
        coco = json.load(f)

    # Original category ID -> category name
    old_categories = {
        c["id"]: c["name"].strip().lower()
        for c in coco["categories"]
    }

    print(f"\n{split}")
    print("Categories found:", old_categories)

    # Normalize category IDs
    valid_annotations = []

    for ann in coco["annotations"]:

        old_id = ann["category_id"]
        class_name = old_categories.get(old_id)

        if class_name not in NAME_TO_ID:
            print(
                f"WARNING: ignoring unknown class "
                f"'{class_name}' (ID {old_id})"
            )
            continue

        new_ann = ann.copy()
        new_ann["category_id"] = NAME_TO_ID[class_name]

        valid_annotations.append(new_ann)

    # Copy all images
    for image in coco["images"]:

        src_img = src / image["file_name"]
        dst_img = dst / image["file_name"]

        dst_img.parent.mkdir(parents=True, exist_ok=True)

        if src_img.exists():
            shutil.copy2(src_img, dst_img)

    new_coco = {
        "info": coco.get("info", {}),
        "licenses": coco.get("licenses", []),
        "images": coco["images"],
        "annotations": valid_annotations,
        "categories": FINAL_CLASSES,
    }

    with open(
        dst / "_annotations.coco.json",
        "w",
        encoding="utf-8"
    ) as f:
        json.dump(new_coco, f)

    print(
        "Images:",
        len(new_coco["images"]),
        "| Annotations:",
        len(valid_annotations)
    )


def main():

    if OUTPUT.exists():
        shutil.rmtree(OUTPUT)

    for split in ["train", "valid", "test"]:
        process_split(split)

    print("\n================================")
    print("FIXED DATASET CREATED")
    print("================================")
    print(OUTPUT)


if __name__ == "__main__":
    main()