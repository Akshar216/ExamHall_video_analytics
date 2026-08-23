from pathlib import Path
import json
import shutil


# ============================================================
# PATHS
# ============================================================

AI_ENGINE = Path(__file__).resolve().parent.parent
DATA = AI_ENGINE / "data"

DATASET_1 = DATA / "Combined_with_chit_fixed"
DATASET_2 = DATA / "New_data_set_with_chit"

OUTPUT = DATA / "COMBINED_CHIT_FINAL"

SPLITS = ["train", "valid", "test"]

IMAGE_EXTENSIONS = {
    ".jpg",
    ".jpeg",
    ".png",
    ".bmp",
    ".webp"
}


# ============================================================
# FIND JSON
# ============================================================

def find_json(folder):

    json_files = list(folder.rglob("*.json"))

    if not json_files:
        return None

    # Prefer COCO annotation files
    for f in json_files:

        if "annotation" in f.name.lower():
            return f

        if "coco" in f.name.lower():
            return f

    # Otherwise use first JSON
    return json_files[0]


# ============================================================
# FIND IMAGES
# ============================================================

def find_images(folder):

    images = []

    for f in folder.rglob("*"):

        if (
            f.is_file()
            and f.suffix.lower() in IMAGE_EXTENSIONS
        ):
            images.append(f)

    return images


# ============================================================
# LOAD DATASET
# ============================================================

def load_dataset(dataset, split):

    folder = dataset / split

    print(f"\nChecking:")
    print(folder)

    if not folder.exists():

        print("  ❌ Folder does not exist")

        return None, []

    json_file = find_json(folder)

    images = find_images(folder)

    print(
        f"  JSON   : "
        f"{json_file}"
    )

    print(
        f"  Images : "
        f"{len(images)}"
    )

    if json_file is None:

        print("  ❌ No JSON found")

        return None, images

    with open(
        json_file,
        "r",
        encoding="utf-8"
    ) as f:

        coco = json.load(f)

    print(
        f"  COCO images      : "
        f"{len(coco.get('images', []))}"
    )

    print(
        f"  COCO annotations : "
        f"{len(coco.get('annotations', []))}"
    )

    print("  Categories:")

    for c in coco.get("categories", []):

        print(
            f"    {c['id']} -> {c['name']}"
        )

    return coco, images


# ============================================================
# MERGE
# ============================================================

def merge_split(split):

    print("\n")
    print("=" * 70)
    print(f"MERGING {split.upper()}")
    print("=" * 70)

    coco1, physical_images1 = load_dataset(
        DATASET_1,
        split
    )

    coco2, physical_images2 = load_dataset(
        DATASET_2,
        split
    )

    if coco1 is None and coco2 is None:

        print(
            f"\n❌ Nothing found for {split}"
        )

        return

    # --------------------------------------------------------
    # Output
    # --------------------------------------------------------

    output_split = OUTPUT / split

    output_split.mkdir(
        parents=True,
        exist_ok=True
    )

    # --------------------------------------------------------
    # Categories
    # --------------------------------------------------------

    categories = []

    category_name_to_id = {}

    next_category_id = 1

    def add_categories(coco):

        nonlocal next_category_id

        if coco is None:
            return

        for category in coco.get(
            "categories",
            []
        ):

            name = category["name"]

            if name not in category_name_to_id:

                category_name_to_id[name] = (
                    next_category_id
                )

                categories.append({
                    "id": next_category_id,
                    "name": name,
                    "supercategory":
                        category.get(
                            "supercategory",
                            "object"
                        )
                })

                next_category_id += 1

    add_categories(coco1)
    add_categories(coco2)

    print("\nFINAL CATEGORIES:")

    for c in categories:

        print(
            f"  {c['id']} -> {c['name']}"
        )

    # --------------------------------------------------------
    # Category maps
    # --------------------------------------------------------

    def make_category_map(coco):

        result = {}

        if coco is None:
            return result

        for category in coco.get(
            "categories",
            []
        ):

            result[
                category["id"]
            ] = category_name_to_id[
                category["name"]
            ]

        return result

    category_map1 = make_category_map(coco1)
    category_map2 = make_category_map(coco2)

    # --------------------------------------------------------
    # Final COCO
    # --------------------------------------------------------

    final_images = []
    final_annotations = []

    next_image_id = 1
    next_annotation_id = 1

    # ========================================================
    # DATASET 1
    # ========================================================

    if coco1 is not None:

        print("\nCopying Dataset 1...")

        image_map = {}

        for image in coco1.get(
            "images",
            []
        ):

            old_id = image["id"]

            new_id = next_image_id

            next_image_id += 1

            image_map[old_id] = new_id

            original_name = Path(
                image["file_name"]
            ).name

            new_name = (
                f"dataset1_{new_id}_"
                f"{original_name}"
            )

            # Find source image
            source = (
                DATASET_1 /
                split /
                image["file_name"]
            )

            if not source.exists():

                matches = list(
                    (
                        DATASET_1 /
                        split
                    ).rglob(original_name)
                )

                if matches:
                    source = matches[0]

            if not source.exists():

                print(
                    f"  ⚠️ Missing image: "
                    f"{original_name}"
                )

                continue

            shutil.copy2(
                source,
                output_split / new_name
            )

            new_image = image.copy()

            new_image["id"] = new_id
            new_image["file_name"] = new_name

            final_images.append(
                new_image
            )

        # Annotations
        for ann in coco1.get(
            "annotations",
            []
        ):

            if ann["image_id"] not in image_map:
                continue

            new_ann = ann.copy()

            new_ann["id"] = next_annotation_id

            next_annotation_id += 1

            new_ann["image_id"] = (
                image_map[
                    ann["image_id"]
                ]
            )

            new_ann["category_id"] = (
                category_map1[
                    ann["category_id"]
                ]
            )

            final_annotations.append(
                new_ann
            )

    # ========================================================
    # DATASET 2
    # ========================================================

    if coco2 is not None:

        print("\nCopying Dataset 2...")

        image_map = {}

        for image in coco2.get(
            "images",
            []
        ):

            old_id = image["id"]

            new_id = next_image_id

            next_image_id += 1

            image_map[old_id] = new_id

            original_name = Path(
                image["file_name"]
            ).name

            new_name = (
                f"dataset2_{new_id}_"
                f"{original_name}"
            )

            # Find source image
            source = (
                DATASET_2 /
                split /
                image["file_name"]
            )

            if not source.exists():

                matches = list(
                    (
                        DATASET_2 /
                        split
                    ).rglob(original_name)
                )

                if matches:
                    source = matches[0]

            if not source.exists():

                print(
                    f"  ⚠️ Missing image: "
                    f"{original_name}"
                )

                continue

            shutil.copy2(
                source,
                output_split / new_name
            )

            new_image = image.copy()

            new_image["id"] = new_id
            new_image["file_name"] = new_name

            final_images.append(
                new_image
            )

        # Annotations
        for ann in coco2.get(
            "annotations",
            []
        ):

            if ann["image_id"] not in image_map:
                continue

            new_ann = ann.copy()

            new_ann["id"] = next_annotation_id

            next_annotation_id += 1

            new_ann["image_id"] = (
                image_map[
                    ann["image_id"]
                ]
            )

            new_ann["category_id"] = (
                category_map2[
                    ann["category_id"]
                ]
            )

            final_annotations.append(
                new_ann
            )

    # ========================================================
    # WRITE JSON
    # ========================================================

    final_coco = {

        "info": {
            "description":
                "COMBINED_CHIT_FINAL"
        },

        "licenses": [],

        "categories": categories,

        "images": final_images,

        "annotations":
            final_annotations
    }

    json_path = (
        output_split /
        "_annotations.coco.json"
    )

    with open(
        json_path,
        "w",
        encoding="utf-8"
    ) as f:

        json.dump(
            final_coco,
            f,
            indent=2
        )

    # ========================================================
    # RESULT
    # ========================================================

    print("\n" + "-" * 70)

    print(
        f"FINAL {split}:"
    )

    print(
        f"Images      : "
        f"{len(final_images)}"
    )

    print(
        f"Annotations : "
        f"{len(final_annotations)}"
    )

    print(
        f"JSON        : "
        f"{json_path}"
    )

    print(
        f"Folder      : "
        f"{output_split}"
    )


# ============================================================
# MAIN
# ============================================================

def main():

    print("\n")
    print("=" * 70)
    print("        COMBINED CHIT DATASET CREATOR")
    print("=" * 70)

    print("\nAI ENGINE:")
    print(AI_ENGINE)

    print("\nDATA:")
    print(DATA)

    print("\nDATASET 1:")
    print(DATASET_1)

    print("\nDATASET 2:")
    print(DATASET_2)

    print("\nOUTPUT:")
    print(OUTPUT)

    # --------------------------------------------------------
    # Verify source folders
    # --------------------------------------------------------

    if not DATASET_1.exists():

        print(
            "\n❌ DATASET 1 NOT FOUND:"
        )

        print(DATASET_1)

        return

    if not DATASET_2.exists():

        print(
            "\n❌ DATASET 2 NOT FOUND:"
        )

        print(DATASET_2)

        return

    print(
        "\n✅ Both source datasets found."
    )

    # --------------------------------------------------------
    # Remove old output
    # --------------------------------------------------------

    if OUTPUT.exists():

        print(
            "\nRemoving old "
            "COMBINED_CHIT_FINAL..."
        )

        shutil.rmtree(OUTPUT)

    # --------------------------------------------------------
    # Create new output
    # --------------------------------------------------------

    OUTPUT.mkdir(
        parents=True,
        exist_ok=True
    )

    # --------------------------------------------------------
    # Merge
    # --------------------------------------------------------

    for split in SPLITS:

        merge_split(split)

    # --------------------------------------------------------
    # Final check
    # --------------------------------------------------------

    print("\n")
    print("=" * 70)
    print("             COMPLETE")
    print("=" * 70)

    print(
        "\nCreated:"
    )

    print(OUTPUT)

    print("\nFinal structure:")

    for split in SPLITS:

        folder = OUTPUT / split

        if folder.exists():

            files = list(
                folder.iterdir()
            )

            print(
                f"\n{split}/"
            )

            print(
                f"  {len(files)} files"
            )

            for f in files[:5]:

                print(
                    f"  - {f.name}"
                )

    print("\n")


# ============================================================
# RUN
# ============================================================

if __name__ == "__main__":
    main()