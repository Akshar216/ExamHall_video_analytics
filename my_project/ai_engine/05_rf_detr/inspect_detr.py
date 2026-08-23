from rfdetr import RFDETRBase

CHECKPOINT = r"C:\my_project\ai_engine\05_rf_detr\training_39_chit_only\checkpoint_best_ema.pth"

IMAGE = r"C:\my_project\ai_engine\data\combined_exam_final\valid\dataset_1.v1i.coco_valid_562.jpg"


model = RFDETRBase(
    num_classes=5,
    patch_size=16,
    pretrain_weights=CHECKPOINT,
    resolution=512,
)

print("MODEL LOADED")

print("\nRunning normal RF-DETR inference...")

result = model.predict(
    IMAGE,
    threshold=0.01,
)

print("\nRESULT:")
print(result)

print("\nNumber of detections:")
print(len(result))

print("\nBoxes:")
print(result.xyxy)

print("\nClasses:")
print(result.class_id)

print("\nConfidence:")
print(result.confidence)