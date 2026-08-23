# 05_rf_detr: RF-DETR Object Detection & Suspicious Item Identification

This module implements the **RF-DETR (Real-Time Detection Transformer)** object detection subsystem within the **Exam Hall Video Analytics** pipeline. It is responsible for localizing invigilators, candidates, and suspicious cheating aids (smartphones, chits, earphones, smartwatches) in real-time or offline video feeds.

---

## Table of Contents

1. [Overview & Role in Pipeline](#1-overview--role-in-pipeline)
2. [Target Classes & Taxonomy](#2-target-classes--taxonomy)
3. [Model Architecture](#3-model-architecture)
4. [Directory & File Inventory](#4-directory--file-inventory)
5. [Dataset Preparation & Data Engineering](#5-dataset-preparation--data-engineering)
6. [Training & Fine-Tuning](#6-training--fine-tuning)
7. [Validation & Model Evaluation](#7-validation--model-evaluation)
8. [Inference & Inspection](#8-inference--inspection)
9. [Git & Large File Management](#9-git--large-file-management)
10. [Troubleshooting & Best Practices](#10-troubleshooting--best-practices)

---

## 1. Overview & Role in Pipeline

The **Exam Hall Video Analytics** architecture executes in sequential stages:

```
[01_preprocessing] ──> [02_motion_detection] ──> [03_motion_estimation] ──> [04_roi_generation]
                                                                                   │
                                                                                   ▼
[08_segmentation] <── [07_event_intelligence] <── [06_sam2] <── [05_rf_detr (Object Detection)]
```

### Module Responsibilities:
- **High-Accuracy Multi-Class Detection:** Detect small objects (chits, earphones, watches) alongside large objects (persons, desks).
- **Transformer-Based Attention:** Utilizes vision transformer (DINOv2) patch features to resist motion blur, occlusions, and varying lighting conditions in CCTV exam footage.
- **Upstream / Downstream Integration:** Receives candidate ROIs or full video frames; outputs localized bounding boxes, class labels, and confidence scores to downstream modules (`06_sam2`, `07_event_intelligence`).

---

## 2. Target Classes & Taxonomy

The model is trained on a standardized **5-class ontology** indexed from `0` to `4`:

| Class ID | Class Name | Supercategory | Description |
| :---: | :---: | :---: | :--- |
| `0` | **`person`** | `exam_hall` | Candidate students and invigilators |
| `1` | **`phone`** | `exam_hall` | Mobile smartphones and mobile communication devices |
| `2` | **`chit`** | `exam_hall` | Paper slips, cheat sheets, unauthorized study notes |
| `3` | **`earphone`** | `exam_hall` | Bluetooth earbuds, wired earphones, discrete audio aids |
| `4` | **`smartwatch`** | `exam_hall` | Wearable smart devices, digital display watches |

### COCO Format Representation
All annotation files adhere to the COCO JSON format:
```json
{
  "categories": [
    {"id": 0, "name": "person", "supercategory": "exam_hall"},
    {"id": 1, "name": "phone", "supercategory": "exam_hall"},
    {"id": 2, "name": "chit", "supercategory": "exam_hall"},
    {"id": 3, "name": "earphone", "supercategory": "exam_hall"},
    {"id": 4, "name": "smartwatch", "supercategory": "exam_hall"}
  ]
}
```

---

## 3. Model Architecture

The detector uses **`RFDETRSmall`** (and `RFDETRBase` for high-capacity inference):

```
┌────────────────────────────────────────────────────────────────────────────┐
│                             RF-DETR Architecture                           │
└────────────────────────────────────────────────────────────────────────────┘
  Input Image (512x512 RGB)
         │
         ▼
  ┌──────────────────────────────────────────────────────────────────────┐
  │ Vision Backbone: DINOv2 Windowed Small (dinov2_windowed_small)        │
  │ • Patch Size: 16 (or 14 depending on checkpoint configuration)       │
  │ • Feature Level Extraction: Layers [3, 6, 9, 12]                     │
  │ • Projector Scale: P4 (Hidden Dim: 256)                              │
  └──────────────────────────────────────────────────────────────────────┘
         │
         ▼ Multi-Scale Feature Map
  ┌──────────────────────────────────────────────────────────────────────┐
  │ Transformer Decoder (3 Layers, 2-Stage DETR)                         │
  │ • Object Queries: 300 queries                                        │
  │ • Self-Attention Heads: 8 | Cross-Attention Heads: 16                │
  │ • Group DETR: 13 groups for accelerated convergence during training  │
  │ • Lite Reference Point Refinement & BBox Reparameterization          │
  └──────────────────────────────────────────────────────────────────────┘
         │
         ▼
  ┌──────────────────────────────────────────────────────────────────────┐
  │ Output Prediction Heads                                              │
  │ • Classification Head (IA-BCE Loss) ──> Class Logits [300, 5]        │
  │ • Box Regression Head (L1 + GIoU Loss) ──> Bounding Boxes [300, 4]   │
  └──────────────────────────────────────────────────────────────────────┘
```

### Key Hyperparameters:
- **Input Resolution:** `512x512` pixels
- **Loss Functions:** Task-aligned Classification IA-BCE (`cls_loss_coef: 1.0`) + Bounding Box L1 + GIoU Loss
- **Optimizer:** `AdamW` (learning rate `1e-4`, encoder lr `1.5e-4`, weight decay `1e-4`)
- **Exponential Moving Average (EMA):** Decay rate `0.993` with checkpoint saving of `checkpoint_best_ema.pth`

---

## 4. Directory & File Inventory

```
ai_engine/05_rf_detr/
├── README.md                      # This documentation file
├── README.dataset.txt             # Upstream Roboflow dataset citation & license (CC BY 4.0)
├── README.roboflow.txt            # Roboflow export metadata and image counts
├── __init__.py                    # Python package initialization
│
├── config/                        # Optional YAML/JSON runtime configuration overrides
│
├── checkpoint_39.ckpt             # Base Lightning checkpoint at epoch 39 (Git LFS / large file)
├── checkpoint_39.ckpt.zip         # Compressed archive of base checkpoint 39
├── checkpoint_keys.txt            # Dump of all state_dict layer keys for weight mapping validation
│
├── prepare_chit_data.py           # Script to filter and re-map new chit data to 5 classes
├── filter_datasets.py             # Script to extract phone + chit subsets from raw Roboflow annotations
├── merge_chit_data.py             # Pipeline script to merge baseline COCO dataset with new chit dataset
├── fix_categories.py              # Script to normalize and sanitize category ID mappings (0-indexed)
├── check_image.py                 # Ground truth inspection utility for specific image files
├── inspect_paper_single.py        # Visual inspection script using Matplotlib for paper annotations
│
├── train.py                       # Main fine-tuning script (Epoch 39 -> 44)
├── validate.py                    # Validation script for PyTorch Lightning checkpoint (checkpoint_39.ckpt)
├── validate_epoch44.py            # Validation script for fine-tuned EMA model (checkpoint_best_ema.pth)
├── inspect_detr.py                # Standalone inference and detection test script
│
├── training_39_chit_only/         # Fine-tuning output directory (epochs 39-44)
│   ├── training_config.json       # Exact training parameters and architecture config
│   ├── metrics.csv                # Per-epoch loss and mAP metrics
│   ├── checkpoint_best_ema.pth    # Best EMA model weights
│   ├── checkpoint_best_regular.pth# Best non-EMA model weights
│   └── last_ema.pth               # Final epoch EMA model weights
│
└── training_chit_10_more/         # Extended 20-epoch training run artifacts
    ├── training_config.json       # Run configuration
    ├── metrics.csv                # Complete metric history
    └── checkpoint_best_ema.pth    # Best weights from 20-epoch run
```

---

## 5. Dataset Preparation & Data Engineering

The dataset pipeline reconciles datasets from diverse Roboflow exports and standardizes category IDs into the uniform `0..4` scheme.

### Workflow:

```
[Raw Roboflow Export] (new_chit_data)
        │
        ├──> prepare_chit_data.py / filter_datasets.py (Filters classes -> Chit:2, Phone:1)
        │
        └──> merge_chit_data.py
                ├── Reads combined_exam_final (Old: 1..5 converted to 0..4)
                ├── Reads new_chit_data (Chit/Phone mapped into 2/1)
                └── Outputs combined_with_chit (Unified 0..4 IDs & non-overlapping filenames)
                        │
                        └──> fix_categories.py ──> combined_with_chit_fixed
```

### 1. Preparing Chit Data (`prepare_chit_data.py` & `filter_datasets.py`)
Remaps disparate source labels into standard classes:
```python
CLASS_MAP = {
    "chits-hand-phone": 2,  # mapped to chit
    "chit": 2,
    "phone": 1,
}
```
Images without target annotations are pruned to prevent noisy background updates during targeted fine-tuning.

### 2. Merging Datasets (`merge_chit_data.py`)
Combines existing exam hall images with new specialized cheat sheet data:
- Prefixes filenames with `old_` and `new_chit_` to prevent collisions.
- Re-indexes all `image_id` and `annotation_id` sequences continuously.
- Validates category ID invariants (`0 <= category_id <= 4`).

### 3. Category ID Sanitization (`fix_categories.py`)
Ensures strict zero-indexed schema compatibility across `train`, `valid`, and `test` splits.

---

## 6. Training & Fine-Tuning

### Executing Training:
Run the fine-tuning script from the workspace or module directory:
```bash
python ai_engine/05_rf_detr/train.py
```

### Key Code Structure (`train.py`):
```python
from rfdetr import RFDETRSmall

CHECKPOINT = r"C:\my_project\ai_engine\05_rf_detr\checkpoint_39.ckpt"
DATASET = r"C:\my_project\ai_engine\data\new_chit_filtered"
OUTPUT = r"C:\my_project\ai_engine\05_rf_detr\training_39_chit_only"

model = RFDETRSmall(
    num_classes=5,
    patch_size=16,
)

model.train(
    dataset_dir=DATASET,
    resume=CHECKPOINT,
    epochs=44,              # Resumes from 39, runs 5 additional epochs
    batch_size=1,
    grad_accum_steps=8,     # Effective batch size of 8
    resolution=512,
    device="cuda",
    num_workers=1,
    output_dir=OUTPUT,
    checkpoint_interval=1,
    eval_interval=1,
)
```

### Training Progress & Metric Highlights (`metrics.csv`):
| Epoch | Step | Train Loss | val/mAP_50 | val/mAP_50_95 | val/AP (chit) | val/AP (phone) | val/F1 |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **40** | 17620 | 8.545 | 0.0670 | 0.0243 | 0.0192 | 0.0295 | 0.1619 |
| **41** | 17641 | 8.249 | 0.1022 | 0.0329 | 0.0279 | 0.0379 | 0.1721 |
| **42** | 17662 | 7.884 | 0.1614 | 0.0677 | 0.0915 | 0.0439 | 0.2313 |
| **43** | 17683 | 7.661 | **0.1725**| **0.0671** | **0.0862** | **0.0480** | **0.2741** |

---

## 7. Validation & Model Evaluation

### Validation Scripts:
- **`validate.py`**: Validates raw Lightning checkpoint weights against standard datasets. It strips `model.` prefixes from state dict keys and maps weights safely into `RFDETRSmall`.
- **`validate_epoch44.py`**: Evaluates the best EMA fine-tuned weights (`checkpoint_best_ema.pth`) on the validation split.

### Running Validation:
```bash
python ai_engine/05_rf_detr/validate_epoch44.py
```

### Evaluation Output Breakdown:
```
========================================
EPOCH 44 / CHIT FINE-TUNED MODEL
OLD DATASET VALIDATION
========================================
Checkpoint: C:\my_project\ai_engine\05_rf_detr\training_39_chit_only\checkpoint_best_ema.pth
Dataset:    C:\my_project\ai_engine\data\combined_exam_final

Validation classes:
  0 -> person
  1 -> phone
  2 -> chit
  3 -> earphone
  4 -> smartwatch

STARTING VALIDATION...
Evaluation returns:
  • mAP@50: 0.1725
  • mAP@50:95: 0.0671
  • Precision / Recall / F1 curves
```

---

## 8. Inference & Inspection

### Single Image Inference (`inspect_detr.py`):
```python
from rfdetr import RFDETRBase

CHECKPOINT = r"C:\my_project\ai_engine\05_rf_detr\training_39_chit_only\checkpoint_best_ema.pth"
IMAGE = r"C:\my_project\ai_engine\data\combined_exam_final\valid\dataset_1.v1i.coco_valid_562.jpg"

model = RFDETRBase(
    num_classes=5,
    patch_size=16,
    pretrain_weights=CHECKPOINT,
    resolution=512,
)

# Run inference
result = model.predict(IMAGE, threshold=0.25)

print("Detected Bounding Boxes (XYXY):", result.xyxy)
print("Detected Class IDs:", result.class_id)
print("Confidence Scores:", result.confidence)
```

### Visual Ground Truth Checking (`inspect_paper_single.py`):
Renders high-resolution bounding box overlays on test images with Matplotlib to verify ground-truth alignment.

---

## 9. Git & Large File Management

### Handling Checkpoint Files:
Checkpoints (`.ckpt`, `.pth`, `.pt`, `.zip`) are large binary files (>100MB-500MB). 

1. **`.gitignore` Rules:**
   Ensure weights are excluded from direct git commits:
   ```gitignore
   *.pt
   *.pth
   *.ckpt
   *.zip
   *.onnx
   training_*/
   ```
2. **Git LFS (Large File Storage):**
   If tracking model checkpoints in git is required:
   ```bash
   git lfs install
   git lfs track "*.ckpt"
   git lfs track "*.pth"
   git add .gitattributes
   ```
3. **Artifact Releases:**
   For production deployments, store exported `.pth` weights in cloud storage (S3/GCS/Roboflow Universe/HuggingFace Model Hub) and load via `pretrain_weights` configuration.

---

## 10. Troubleshooting & Best Practices

| Issue / Symptom | Potential Cause | Solution |
| :--- | :--- | :--- |
| **CUDA Out of Memory (OOM)** | Large batch size or high image resolution | Set `batch_size=1`, increase `grad_accum_steps` (e.g. 8 or 16), keep `resolution=512`. |
| **Missing state_dict keys during load** | Lightning checkpoints wrap weights under `model.<layer>` | Use dictionary key stripping: `k[6:] if k.startswith("model.") else k` (see `validate.py`). |
| **Patch Size Mismatch (14 vs 16)** | Pretrained backbone was built with a different patch resolution | Ensure `patch_size=16` is passed consistently to `RFDETRSmall(...)`. |
| **Empty or zero detections** | Confidence threshold too high | Lower prediction threshold (e.g. `threshold=0.05` to `0.20`) during initial debugging in `inspect_detr.py`. |
| **Windows Multiprocessing Error** | `num_workers > 1` on Windows PyTorch DataLoader | Set `num_workers=1` or `num_workers=0` in `model.train()` and `model.evaluate()`. |

---
*Maintained as part of the Exam Hall Video Analytics Core AI Engine.*
