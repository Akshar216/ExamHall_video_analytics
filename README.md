# PrOwL — Exam Hall Video Analytics

Offline CCTV video analytics pipeline and Django web portal for automated exam hall integrity monitoring. The system processes recorded examination hall footage through an 8-stage computer vision pipeline to detect and verify prohibited items (mobile phones, paper chits, earphones, and smartwatches), track suspicious incidents over time, score overall hall risk, and produce an interactive inspection report.

---

## Architecture Overview

```mermaid
flowchart LR
    V["Recorded CCTV Video"] --> S1["01 Preprocessing<br/>Frames + Metadata"]
    S1 --> S2["02 Motion Detection<br/>MOG2 / KNN / Diff"]
    S2 --> S3["03 Motion Estimation<br/>Optical Flow Vectors"]
    S3 --> S4["04 ROI Generation<br/>Clustered ROIs"]
    S4 --> S5["05 RF-DETR<br/>Object Detection"]
    S5 --> S6["06 SAM 2<br/>Segmentation + Pixel Check"]
    S6 --> S7["07 Event Intelligence<br/>Tracking + Risk Score"]
    S7 --> S8["08 Segmentation<br/>HUD Video + Dashboard"]
```

The repository has two main components inside `my_project/`:

- **AI Engine (`my_project/ai_engine/`)** — Modular 8-stage computer vision pipeline orchestrated by `run_pipeline.py` (with a root-level wrapper at `./run_pipeline.py`).
- **Django Web App (`my_project/ui/`, `my_project/core_app/`)** — Web interface branded as **PrOwL**, providing authentication (local + `django-allauth` social login), video/session upload, dashboard, analytics, reports, and settings views.

---

## Project Structure

```text
ExamHall_video_analytics/
├── docs/
│   └── slide1.html                       # PrOwL pitch-deck title slide
├── notebooks/
│   └── rf_detr_training.ipynb            # Empty placeholder notebook for RF-DETR training
├── my_project/
│   ├── manage.py                         # Django CLI entrypoint
│   ├── db.sqlite3                        # Local SQLite database
│   ├── ui/                               # Django project config (settings, urls, asgi, wsgi)
│   ├── core_app/                         # Django app (views, urls, forms, models, admin, tests)
│   ├── templates/                        # HTML templates (login, signup, dashboard, upload, analytics, reports, settings, landing, base)
│   ├── static/                           # CSS and image assets (logo, watermark, avatar)
│   ├── outputs/                          # Committed sample pipeline outputs (Stages 01–06)
│   └── ai_engine/
│       ├── __init__.py                   # Unified exports & clean stage aliases
│       ├── run_pipeline.py               # Stages 1–8 pipeline orchestrator (CLI)
│       ├── visual_dashboard.py           # Standalone interactive HTML dashboard generator
│       ├── test_pipeline_e2e.py          # Synthetic end-to-end integration test (Stages 1–8)
│       ├── 01_preprocessing/             # Stage 1: Frame extraction & metadata
│       ├── 02_motion_detection/          # Stage 2: Background subtraction & motion boxes
│       ├── 03_motion_estimation/         # Stage 3: Optical flow vectors & noise pruning
│       ├── 04_roi_generation/            # Stage 4: Spatial clustering & padded ROIs
│       ├── 05_rf_detr/                   # Stage 5: RF-DETR detector, training/data scripts & run logs
│       ├── 06_sam2/                      # Stage 6: SAM 2 segmentation & chit-vs-phone pixel verification
│       ├── 07_event_intelliigence/       # Stage 7: Temporal incident tracking & risk scoring*
│       └── 08_segmentation/              # Stage 8: Composite HUD overlays & video export
├── run_pipeline.py                       # Root wrapper invoking my_project/ai_engine/run_pipeline.py
├── requirements.txt                      # Core Python & ML dependencies
├── .gitignore
└── README.md
```

> `*` The directory name `07_event_intelliigence` retains its original spelling to match existing imports inside `my_project/ai_engine/__init__.py` and `my_project/ai_engine/run_pipeline.py`.

---

## Pipeline Stages

| Stage | Directory | Description | Key Outputs |
| :---: | :--- | :--- | :--- |
| 1 | `01_preprocessing` | Extracts video frames at a configurable FPS (default `2.0`), preserves frame indices/timestamps, supports resume and optional CLAHE/downscaling. ([docs](my_project/ai_engine/01_preprocessing/README.md)) | `frames/`, `frame_metadata.json`, `video_summary.json` |
| 2 | `02_motion_detection` | Detects motion regions using `MOG2`, `KNN`, or `FRAME_DIFF` with Gaussian smoothing, shadow suppression, morphology, area filtering, and box merging. ([docs](my_project/ai_engine/02_motion_detection/README.md)) | `motion_detection.json`, `motion_summary.json`, optional `masks/` & `annotated/` |
| 3 | `03_motion_estimation` | Computes dense optical flow (`DIS` or `Farneback`) velocity vectors and filters out static/low-magnitude noise. ([docs](my_project/ai_engine/03_motion_estimation/README.md)) | `motion_estimation.json`, `motion_estimation_summary.json` |
| 4 | `04_roi_generation` | Clusters nearby motion regions, adds contextual padding (`0.15`), clamps to frame bounds, and optionally falls back to full frame. ([docs](my_project/ai_engine/04_roi_generation/README.md)) | `roi_generation.json`, `roi_summary.json`, optional `annotated_rois/` |
| 5 | `05_rf_detr` | Runs fine-tuned `RFDETRSmall` (DINOv2 backbone, `512×512`) on Stage 4 ROIs or full frames across 5 classes. ([docs](my_project/ai_engine/05_rf_detr/README.md)) | `detections.json`, `suspicious_alerts.json`, `detection_summary.json`, `detections/` |
| 6 | `06_sam2` | Runs SAM 2 (`sam2_hiera_tiny`) segmentation and pixel-level feature analysis (whiteness, dark glass, specular glare, aspect ratio/bezel regularity, text density) to cross-verify and reclassify `chit` vs `phone`. | `verified_detections.json`, `suspicious_alerts.json`, `needs_review.json`, `segmented/`, `verified_images/` |
| 7 | `07_event_intelliigence` | Links frame-level detections across time using IoU tracking (`0.25`) into cheating incidents and computes a hall integrity risk score. | Event intelligence JSON & summary |
| 8 | `08_segmentation` | Renders composite HUD frames (motion vectors, ROIs, DETR boxes, SAM 2 masks, risk banner), encodes composite video, and generates an interactive HTML inspection report via `visual_dashboard.py`. | Composite video, rendered frames, `<video_id>_dashboard.html` |

### Detection Classes (Stage 5)

| Class ID | Label | Risk Weight (Stage 7) |
| :---: | :--- | :---: |
| `0` | `person` | `0.0` |
| `1` | `phone` | `95.0` |
| `2` | `chit` | `90.0` |
| `3` | `earphone` | `85.0` |
| `4` | `smartwatch` | `80.0` |

Stage 7 hall risk severity thresholds: **Critical** (≥ `85`), **High** (≥ `65`), **Medium** (≥ `40`).

---

## Setup & Installation

1. **Create and activate a virtual environment**
   ```bash
   python -m venv .venv
   # Windows (PowerShell)
   .\.venv\Scripts\Activate.ps1
   # Linux / macOS
   source .venv/bin/activate
   ```

2. **Install AI pipeline dependencies**
   ```bash
   pip install -r requirements.txt
   ```
   > Core packages in `requirements.txt`: `numpy`, `opencv-python`, `Pillow`, `PyYAML`, `ffmpeg-python`, `rfdetr`, `torch`, `torchvision`, `scikit-learn`, `matplotlib`, `tqdm`.

3. **Web UI dependencies (optional — for the Django portal)**  
   `requirements.txt` does not currently include the web dependencies. To run the Django app in `my_project/`, install Django (project created with `4.2.30`) and `django-allauth`:
   ```bash
   pip install django==4.2.30 django-allauth
   ```

4. **Model weights (for Stage 5 RF-DETR inference)**  
   Checkpoint files (`*.pth`, `*.ckpt`, `*.pt`, `*.onnx`) are excluded via `.gitignore`. Place your fine-tuned checkpoint in one of the default search paths or pass `--checkpoint`:
   - `my_project/ai_engine/05_rf_detr/training_39_chit_only/checkpoint_best_ema.pth`
   - `my_project/ai_engine/05_rf_detr/training_chit_10_more/checkpoint_best_ema.pth`
   - `my_project/ai_engine/05_rf_detr/checkpoint_39.ckpt`

---

## Usage

### Run the Full 8-Stage Pipeline

From the repository root:

```bash
python run_pipeline.py --video path/to/video.mp4 --fps 2.0 --threshold 0.20 --visualize
```

| Flag | Default | Description |
| :--- | :--- | :--- |
| `--video` | Auto-discover | Path to input video (`.mp4`, `.mkv`, `.avi`, `.mov`). If omitted, searches `my_project/media/uploads/`. |
| `--fps` | `2.0` | Target frame extraction rate for Stage 1. |
| `--output` | `outputs` | Root output directory (resolved relative to `my_project/` when relative). |
| `--threshold` | `0.20` | RF-DETR confidence threshold for Stage 5. |
| `--checkpoint` | Default EMA | Custom path to fine-tuned RF-DETR weights. |
| `--device` | `auto` | Inference device: `cuda`, `cpu`, or `auto`. |
| `--use-rois` | `True` | Enable Stage 4 ROI-guided localized detection in Stage 5. |
| `--visualize` | `True` | Save annotated frames, masks, and visual outputs. |
| `--overwrite` | `False` | Force re-extraction of Stage 1 frames instead of resuming from cache. |

Outputs are written under `my_project/<output>/01_preprocessing/` through `08_segmentation/`, plus the interactive report at `my_project/<output>/<video_id>/<video_id>_dashboard.html`.

### Run the End-to-End Test

```bash
python my_project/ai_engine/test_pipeline_e2e.py
```

Generates a synthetic 90-frame (`1280×720`, 30 FPS) mock CCTV clip and runs Stages 1–8.

### Run Individual Stages

From `my_project/`, see each stage's README for full CLI options:

- Stage 1: `python -m ai_engine.01_preprocessing.video_preprocessor --video media/uploads/exam_01.mp4 --fps 2.0`
- Stage 2: `python ai_engine/02_motion_detection/motion_pipeline.py --input-dir outputs/01_preprocessing/exam_01 --method MOG2`
- Stage 3: `python ai_engine/03_motion_estimation/estimation_pipeline.py --prep-dir outputs/01_preprocessing/exam_01 --motion-dir outputs/02_motion_detection/exam_01`
- Stage 4: `python ai_engine/04_roi_generation/roi_pipeline.py --prep-dir outputs/01_preprocessing/exam_01 --est-dir outputs/03_motion_estimation/exam_01`

### Run the Django Web App

```bash
cd my_project
python manage.py runserver
```

Configured routes (`ui/urls.py` & `core_app/urls.py`):

| Route | Purpose |
| :--- | :--- |
| `/` | Login page (default route) |
| `/signup/` | User registration |
| `/dashboard/` | Main dashboard (login required) |
| `/upload/` | Video & seating sheet upload form (login required) |
| `/analytics/` | Analytics & session summary view (login required) |
| `/reports/` | Reports page |
| `/settings/` | Settings page |
| `/logout/` | Sign out |
| `/accounts/` | `django-allauth` authentication & social login routes (Google, Apple, Facebook) |
| `/i18n/` | Language switching (`en`, `hi`, `es`) |
| `/admin/` | Django admin interface |

---

## Dataset & Training Logs

Training metadata and scripts live under `my_project/ai_engine/05_rf_detr/`:

- **Dataset citation:** [cheating dataset (Roboflow Universe)](https://universe.roboflow.com/heera-hai/cheating-dataset-dsjht) — CC BY 4.0, 324 images in COCO format (`README.dataset.txt`, `README.roboflow.txt`).
- **Logged training runs:**
  - `training_39_chit/metrics.csv`
  - `training_39_chit_only/metrics.csv` & `training_config.json`
  - `training_chit_10_more/metrics.csv` & `training_config.json`
- **Data/training utilities:** Scripts for merging/filtering/fixing COCO datasets (`prepare_chit_data.py`, `merge_chit_data.py`, `MERGE_CHIT_DATA_1.py`, `merge_datasets.py`, `filter_datasets.py`, `fix_categories.py`), training (`train.py`), validation (`validate.py`, `validate_epoch44.py`), and inspection (`detect_objects.py`, `create_annotated_video.py`, `inspect_detr.py`, `inspect_paper_single.py`, `check_image.py`).

---

## Current Notes & Caveats

- **Django media & live data integration:** `core_app/views.py` (`upload_view`) saves uploads to `settings.MEDIA_ROOT`, which is not yet defined in `my_project/ui/settings.py`. `analytics_view` currently serves session metadata with a placeholder `incidents` list (`[]`).
- **Development settings / secrets:** `my_project/ui/settings.py` contains local development settings (`DEBUG = True`, hardcoded `SECRET_KEY`, and inline Google OAuth app credentials). Move these to environment variables and rotate credentials before deploying or publishing.
- **Hardcoded paths in legacy training scripts:** Several standalone scripts in `my_project/ai_engine/05_rf_detr/` (such as `train.py`, `inspect_detr.py`, and `validate_epoch44.py`) reference Windows absolute paths (`C:\my_project\...`). Update those paths locally before running them.
- **Sample outputs in Git:** `my_project/outputs/` contains committed sample outputs for Stages 01–06 even though `.gitignore` lists `my_project/outputs/`.
- **Empty notebook placeholder:** `notebooks/rf_detr_training.ipynb` is currently a 0-byte placeholder file.
