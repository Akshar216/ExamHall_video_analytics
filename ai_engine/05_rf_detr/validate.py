import json
import torch
from pathlib import Path
from rfdetr import RFDETRSmall


# ============================================================
# PATHS
# ============================================================

CHECKPOINT = r"C:\my_project\ai_engine\05_rf_detr\checkpoint_39.ckpt"

# OLD DATASET
DATASET = r"C:\my_project\ai_engine\data\combined_exam_final"


# ============================================================
# MODEL
# ============================================================

def main():

    print("\n======================================")
    print("CHECKPOINT 39 - OLD DATASET VALIDATION")
    print("======================================")

    print("\nCheckpoint:")
    print(CHECKPOINT)

    print("\nDataset:")
    print(DATASET)

    # --------------------------------------------------------
    # Create correct architecture
    # Checkpoint 39 uses patch_size=16
    # --------------------------------------------------------

    detector = RFDETRSmall(
        num_classes=5,
        patch_size=14,
    )

    print("\nModel created.")

    # --------------------------------------------------------
    # Load Lightning checkpoint
    # --------------------------------------------------------

    checkpoint = torch.load(
        CHECKPOINT,
        map_location="cpu",
        weights_only=False,
    )

    print("\nCheckpoint information:")
    print("Epoch:", checkpoint.get("epoch"))
    print("Global step:", checkpoint.get("global_step"))

    state_dict = checkpoint["state_dict"]

    # Lightning stores weights as model.xxx
    cleaned_state_dict = {}

    for key, value in state_dict.items():

        if key.startswith("model."):
            new_key = key[6:]
        else:
            new_key = key

        cleaned_state_dict[new_key] = value

    print(
        "Checkpoint parameters:",
        len(cleaned_state_dict)
    )

    # --------------------------------------------------------
    # Load weights
    # --------------------------------------------------------

    missing, unexpected = (
        detector.model.model.load_state_dict(
            cleaned_state_dict,
            strict=False,
        )
    )

    print("\nWeight loading:")
    print("Missing keys:", len(missing))
    print("Unexpected keys:", len(unexpected))

    if len(missing) == 0:
        print("[OK] All required weights loaded")

    else:
        print("\nFirst missing keys:")
        print(missing[:10])

    # --------------------------------------------------------
    # Validate dataset exists
    # --------------------------------------------------------

    dataset_path = Path(DATASET)

    if not dataset_path.exists():

        raise FileNotFoundError(
            f"\nDataset does not exist:\n{DATASET}"
        )

    annotation_file = (
        dataset_path
        / "valid"
        / "_annotations.coco.json"
    )

    if not annotation_file.exists():

        raise FileNotFoundError(
            f"\nValidation annotations not found:\n"
            f"{annotation_file}"
        )

    # --------------------------------------------------------
    # Check classes
    # --------------------------------------------------------

    with open(
        annotation_file,
        "r",
        encoding="utf-8",
    ) as f:

        coco = json.load(f)

    print("\nValidation classes:")

    for category in coco["categories"]:

        print(
            f"  {category['id']} -> "
            f"{category['name']}"
        )

    # --------------------------------------------------------
    # Start evaluation
    # --------------------------------------------------------

    print("\n======================================")
    print("STARTING VALIDATION")
    print("======================================\n")

    metrics = detector.evaluate(
        dataset_dir=DATASET,
        split="val",
        num_workers=0,
    )

    # --------------------------------------------------------
    # Print all returned metrics
    # --------------------------------------------------------

    print("\n======================================")
    print("CHECKPOINT 39 RESULTS")
    print("OLD DATASET")
    print("======================================")

    print("\nRaw metrics:")

    if isinstance(metrics, dict):

        for key, value in metrics.items():

            print(
                f"{key}: {value}"
            )

    else:

        print(metrics)

    print("\n======================================")
    print("VALIDATION COMPLETE")
    print("======================================")


if __name__ == "__main__":
    main()