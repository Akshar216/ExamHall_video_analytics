import json
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.patches as patches
from PIL import Image


DATASET = Path("data/filtered/dataset_1.v1i.coco")
SPLIT = "train"
TARGET_CLASS = "paper_candidate"

annotation_file = DATASET / SPLIT / "_annotations.coco.json"

with open(annotation_file, "r", encoding="utf-8") as f:
    data = json.load(f)

categories = {
    c["id"]: c["name"]
    for c in data["categories"]
}

target_ids = {
    cid
    for cid, name in categories.items()
    if name == TARGET_CLASS
}

images = {
    image["id"]: image
    for image in data["images"]
}

# Pick ONE image containing paper_candidate
target_image_id = None

for ann in data["annotations"]:
    if ann["category_id"] in target_ids:
        target_image_id = ann["image_id"]
        break

image_info = images[target_image_id]

image_path = DATASET / SPLIT / image_info["file_name"]

img = Image.open(image_path).convert("RGB")

fig, ax = plt.subplots(figsize=(16, 10))

ax.imshow(img)

count = 0

for ann in data["annotations"]:

    if ann["image_id"] != target_image_id:
        continue

    if ann["category_id"] not in target_ids:
        continue

    x, y, w, h = ann["bbox"]

    rect = patches.Rectangle(
        (x, y),
        w,
        h,
        linewidth=2,
        fill=False
    )

    ax.add_patch(rect)

    count += 1

    ax.text(
        x,
        max(y - 5, 0),
        f"paper {count}",
        fontsize=10,
        bbox=dict(alpha=0.7)
    )

ax.set_title(
    f"{image_info['file_name']} | "
    f"Paper annotations: {count}"
)

ax.axis("off")

plt.tight_layout()
plt.show()

print("Image:", image_info["file_name"])
print("Paper annotations:", count)
print("Image size:", image_info["width"], "x", image_info["height"])