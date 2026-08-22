# 04_roi_generation: Region of Interest (ROI) Clustering & Generation

The **`04_roi_generation`** module serves as **Stage 4** of the offline Exam Hall CCTV Video Analytics pipeline. It transforms raw motion bounding boxes and motion dynamics from Stages 2 and 3 into optimized, clustered, and padded **Regions of Interest (ROIs)** ready for downstream inference by **RF-DETR (Stage 5)**.

---

## 1. Responsibilities & Guarantees

- **Spatial Cluster Merging:** Unites closely neighboring or fragmented motion regions ($d \le \text{threshold}$) into consolidated candidate patches to prevent excessive slicing.
- **Contextual Boundary Padding:** Expands each candidate box proportionally by $\text{padding\_ratio}$ (e.g. 15%) to ensure that candidate subjects (persons, hands, chits) are not cut off at the bounding box boundaries.
- **Strict Boundary Clamping:** Clamps all expanded boxes to $0 \le x_1 < x_2 \le W$ and $0 \le y_1 < y_2 \le H$ without distorting the global coordinate system.
- **Area & Noise Filtering:** Prunes micro-ROIs below $\text{min\_roi\_area}$ to optimize compute efficiency.
- **Configurable Fallback:** Offers full-frame fallback (`[0, 0, W, H]`) when zero motion is present if full-coverage monitoring is enabled.
- **Original Frame Coordinate Preservation:** The original video frame is never permanently cropped or modified; all ROI bounding boxes are strictly mapped to the original frame coordinate space.

---

## 2. Directory Structure

```
ai_engine/04_roi_generation/
├── __init__.py            # Exports ROIGenerator, ROIGenerationConfig, ROIDefinition, FrameROIResult
├── config.py              # ROIGenerationConfig dataclass
├── roi_generator.py       # Core clustering, padding, clamping, and ROI building engine
├── roi_pipeline.py        # CLI execution entrypoint
├── test_roi_generation.py # Unit and integration test suite
└── README.md              # Module documentation
```

---

## 3. Output Format

For an input dataset processed through Stages 1, 2, and 3:

```
outputs/04_roi_generation/exam_01/
├── roi_generation.json    # Array of ROI records (consumed directly by RF-DETR Stage 5)
└── roi_summary.json       # ROI statistics and configuration parameters
```

### `roi_generation.json` Schema:
```json
[
  {
    "frame_number": 0,
    "timestamp": 0.0,
    "rois": []
  },
  {
    "frame_number": 15,
    "timestamp": 0.5,
    "rois": [
      {
        "bbox": [250, 160, 480, 500],
        "area": 78200
      }
    ]
  }
]
```

---

## 4. Usage

### Python API
```python
from ai_engine.04_roi_generation import ROIGenerationConfig, ROIGenerator

config = ROIGenerationConfig(
    padding_ratio=0.15,            # Expand by 15% on each side
    min_roi_area=1200,             # Minimum ROI pixel area
    cluster_distance_threshold=40, # Merge boxes within 40px
    fallback_to_full_frame=False
)

generator = ROIGenerator(config=config)
results, summary = generator.process_pipeline_data(
    preprocessing_dir="outputs/01_preprocessing/exam_01",
    motion_estimation_dir="outputs/03_motion_estimation/exam_01",
    output_dir="outputs/04_roi_generation/exam_01"
)
```

### Command Line Interface (CLI)
```bash
# Generate ROIs from Stage 3 estimation
python ai_engine/04_roi_generation/roi_pipeline.py \
    --prep-dir outputs/01_preprocessing/exam_01 \
    --est-dir outputs/03_motion_estimation/exam_01 \
    --output outputs/04_roi_generation/exam_01 \
    --pad-ratio 0.15 \
    --min-area 1200

# Generate with visual ROI overlays
python ai_engine/04_roi_generation/roi_pipeline.py \
    --prep-dir outputs/01_preprocessing/exam_01 \
    --est-dir outputs/03_motion_estimation/exam_01 \
    --save-annotated
```
