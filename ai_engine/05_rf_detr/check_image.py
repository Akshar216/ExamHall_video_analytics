import json

from pathlib import Path

DATASET = Path(
    r"C:\my_project\ai_engine\data\combined_exam_final"
)

IMAGE_NAME = "dataset_1.v1i.coco_valid_562.jpg"

annotation_file = (
    DATASET
    / "valid"
    / "_annotations.coco.json"
)

with open(annotation_file, "r", encoding="utf-8") as f:
    coco = json.load(f)

for image in coco["images"]:

    if image["file_name"] == IMAGE_NAME:

        print("FOUND IMAGE")
        print("Image ID:", image["id"])
        print("Width:", image["width"])
        print("Height:", image["height"])

        image_id = image["id"]

        anns = [
            a
            for a in coco["annotations"]
            if a["image_id"] == image_id
        ]

        print("\nGROUND TRUTH BOXES:", len(anns))

        for a in anns:
            print(
                "category_id:",
                a["category_id"],
                "bbox:",
                a["bbox"]
            )

        break

else:
    print("IMAGE NOT FOUND")