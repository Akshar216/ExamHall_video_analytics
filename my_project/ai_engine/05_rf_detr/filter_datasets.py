import json
import shutil
from pathlib import Path


SOURCE = Path(
    r"C:\my_project\ai_engine\data\new_chit_data"
)

OUTPUT = Path(
    r"C:\my_project\ai_engine\data\new_chit_filtered"
)


FINAL_CLASSES = [
    {"id": 0, "name": "person", "supercategory": "exam_hall"},
    {"id": 1, "name": "phone", "supercategory": "exam_hall"},
    {"id": 2, "name": "chit", "supercategory": "exam_hall"},
    {"id": 3, "name": "earphone", "supercategory": "exam_hall"},
    {"id": 4, "name": "smartwatch", "supercategory": "exam_hall"},
]


CLASS_MAP = {
    "phone": 1,
    "chit": 2,
}


def process_split(split):

    src_dir = SOURCE / split
    out_dir = OUTPUT / split

    out_dir.mkdir(parents=True, exist_ok=True)

    json_file = src_dir / "_annotations.coco.json"

    with open(json_file, "r", encoding="utf-8") as f:
        coco = json.load(f)

    categories = {
        c["id"]: c["name"].strip().lower()
        for c in coco["categories"]
    }

    print(f"\n{split.upper()}")
    print("Original categories:", categories)

    # Keep only phone + chit annotations
    useful_annotations = []

    for ann in coco["annotations"]:

        class_name = categories.get(
            ann["category_id"]
        )

        if class_name in CLASS_MAP:

            new_ann = ann.copy()

            new_ann["category_id"] = CLASS_MAP[
                class_name
            ]

            useful_annotations.append(new_ann)

    useful_image_ids = {
        ann["image_id"]
        for ann in useful_annotations
    }

    image_map = {}

    new_images = []
    new_annotations = []

    next_image_id = 1
    next_annotation_id = 1

    # Copy only images containing phone/chit
    for image in coco["images"]:

        if image["id"] not in useful_image_ids:
            continue

        old_id = image["id"]

        new_id = next_image_id
        next_image_id += 1

        filename = Path(image["file_name"]).name
        new_filename = f"{split}_{filename}"

        src = src_dir / image["file_name"]
        dst = out_dir / new_filename

        if not src.exists():
            print("Missing:", src)
            continue

        shutil.copy2(src, dst)

        new_image = image.copy()
        new_image["id"] = new_id
        new_image["file_name"] = new_filename

        new_images.append(new_image)

        image_map[old_id] = new_id

    # Rebuild annotations
    for ann in useful_annotations:

        if ann["image_id"] not in image_map:
            continue

        new_ann = ann.copy()

        new_ann["id"] = next_annotation_id
        next_annotation_id += 1

        new_ann["image_id"] = image_map[
            ann["image_id"]
        ]

        new_annotations.append(new_ann)

    final_coco = {
        "info": {
            "description": "New Chit fine-tuning dataset"
        },
        "licenses": [],
        "images": new_images,
        "annotations": new_annotations,
        "categories": FINAL_CLASSES,
    }

    output_json = (
        out_dir / "_annotations.coco.json"
    )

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
        "Images:",
        len(new_images)
    )

    print(
        "Annotations:",
        len(new_annotations)
    )

    print(
        "Category IDs:",
        sorted(
            set(
                a["category_id"]
                for a in new_annotations
            )
        )
    )


def main():

    if OUTPUT.exists():
        shutil.rmtree(OUTPUT)

    for split in [
        "train",
        "valid",
        "test"
    ]:
        process_split(split)

    print("\n================================")
    print("NEW CHIT DATASET READY")
    print("================================")
    print(OUTPUT)


if __name__ == "__main__":
    main()