import json
from pathlib import Path

from rfdetr import RFDETRSmall


CHECKPOINT = r"C:\my_project\ai_engine\05_rf_detr\training_39_chit_only\checkpoint_best_ema.pth"

DATASET = r"C:\my_project\ai_engine\data\combined_exam_final"


def main():

    print("\n========================================")
    print("EPOCH 44 / CHIT FINE-TUNED MODEL")
    print("OLD DATASET VALIDATION")
    print("========================================")

    print("\nCheckpoint:")
    print(CHECKPOINT)

    print("\nDataset:")
    print(DATASET)

    # --------------------------------------------------
    # Load model using the fine-tuned .pth
    # --------------------------------------------------

    model = RFDETRSmall(
        num_classes=5,
        patch_size=16,
        pretrain_weights=CHECKPOINT,
    )

    print("\nModel loaded successfully.")

    # --------------------------------------------------
    # Check validation categories
    # --------------------------------------------------

    annotation_file = (
        Path(DATASET)
        / "valid"
        / "_annotations.coco.json"
    )

    with open(
        annotation_file,
        "r",
        encoding="utf-8",
    ) as f:
        coco = json.load(f)

    print("\nValidation classes:")

    for category in coco["categories"]:
        print(
            f"{category['id']} -> {category['name']}"
        )

    # --------------------------------------------------
    # Evaluate
    # --------------------------------------------------

    print("\n========================================")
    print("STARTING VALIDATION")
    print("========================================\n")

    metrics = model.evaluate(
        dataset_dir=DATASET,
        split="val",
        num_workers=0,
    )

    # --------------------------------------------------
    # Print results
    # --------------------------------------------------

    print("\n========================================")
    print("EPOCH 44 RESULTS")
    print("========================================")

    print(metrics)

    if isinstance(metrics, dict):

        for key, value in metrics.items():
            print(f"{key}: {value}")

    print("\n========================================")
    print("DONE")
    print("========================================")


if __name__ == "__main__":
    main()