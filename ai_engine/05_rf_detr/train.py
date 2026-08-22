from rfdetr import RFDETRSmall


CHECKPOINT = r"C:\my_project\ai_engine\05_rf_detr\checkpoint_39.ckpt"

DATASET = r"C:\my_project\ai_engine\data\new_chit_filtered"

OUTPUT = r"C:\my_project\ai_engine\05_rf_detr\training_39_chit_only"


def main():

    model = RFDETRSmall(
        num_classes=5,
        patch_size=16,
    )

    print("\n======================================")
    print("RF-DETR CHIT FINE-TUNING")
    print("======================================")
    print("Checkpoint :", CHECKPOINT)
    print("Dataset    :", DATASET)
    print("Epochs     : 39 -> 44")
    print("======================================\n")

    model.train(
        dataset_dir=DATASET,

        # Checkpoint 39 + 5 additional epochs
        epochs=44,

        batch_size=1,
        grad_accum_steps=8,

        resolution=512,

        device="cuda",

        # Keep it safe/stable on Windows
        num_workers=1,

        output_dir=OUTPUT,

        # Save/evaluate every epoch
        checkpoint_interval=1,
        eval_interval=1,

        tensorboard=False,
        wandb=False,

        resume=CHECKPOINT,
    )


if __name__ == "__main__":
    main()