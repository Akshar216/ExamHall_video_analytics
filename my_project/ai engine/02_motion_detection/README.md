# 02_motion_detection: Background Subtraction & Motion Region Extraction

The **`02_motion_detection`** module serves as **Stage 2** of the offline Exam Hall CCTV Video Analytics pipeline. It ingests preprocessed video frames produced by `01_preprocessing` and localizes regions of significant physical movement across consecutive time steps.

---

## 1. Responsibilities & Guarantees

- **Background Modeling:** Supports `MOG2` (Gaussian Mixture Models), `KNN` (K-Nearest Neighbors), and `FRAME_DIFF` (Direct frame differencing).
- **Noise & Shadow Suppression:** Filters camera sensor grain via Gaussian pre-filtering and ignores lighting/shadow artifacts.
- **Morphological Structure Solidification:** Applies Close and Dilate morphological kernels to unite fragmented motion blobs into coherent person/hand/item candidates.
- **Contour Filtering & Minimum Area:** Prunes micro-motions (insects, dust, camera thermal noise) while preserving subtle hand and desk movements.
- **Overlapping Box Merging:** Combines overlapping or adjacent bounding boxes to prevent over-fragmentation.
- **Coordinate Integrity:** Keeps all bounding boxes mapped strictly to the original frame dimensions ($[x_1, y_1, x_2, y_2]$ absolute coordinates).

---

## 2. Directory Structure

```
ai_engine/02_motion_detection/
├── __init__.py               # Exports MotionDetector, MotionDetectionConfig, MotionFrameResult
├── config.py                 # MotionDetectionConfig dataclass
├── motion_detector.py        # Core background subtraction, contour extraction & box merging engine
├── motion_pipeline.py        # CLI entrypoint for batch execution
├── test_motion_detection.py  # Unit and integration test suite
└── README.md                 # Module documentation
```

---

## 3. Output Format

For an input preprocessed video folder `outputs/01_preprocessing/exam_01`, execution creates:

```
outputs/02_motion_detection/exam_01/
├── motion_detection.json     # Array of motion records (consumed by 03_motion_estimation)
└── motion_summary.json       # Statistics, frame counts, and parameter record
```

### `motion_detection.json` Schema:
```json
[
  {
    "frame_number": 0,
    "timestamp": 0.0,
    "motion_regions": []
  },
  {
    "frame_number": 15,
    "timestamp": 0.5,
    "motion_regions": [
      [280, 200, 450, 460]
    ]
  }
]
```

---

## 4. Usage

### Python API
```python
from ai_engine.02_motion_detection import MotionDetectionConfig, MotionDetector

config = MotionDetectionConfig(
    method="MOG2",
    min_region_area=400,      # Minimum contour pixel area
    var_threshold=36.0,       # Sensitivity threshold
    merge_overlapping_boxes=True
)

detector = MotionDetector(config=config)
results, summary = detector.process_preprocessed_directory(
    input_dir="outputs/01_preprocessing/exam_01",
    output_dir="outputs/02_motion_detection/exam_01"
)
```

### Command Line Interface (CLI)
```bash
# Run motion detection with MOG2
python ai_engine/02_motion_detection/motion_pipeline.py --input-dir outputs/01_preprocessing/exam_01 --method MOG2 --min-area 400

# Run with visual debugging (saves masks and green-box annotated frames)
python ai_engine/02_motion_detection/motion_pipeline.py --input-dir outputs/01_preprocessing/exam_01 --save-masks --save-annotated
```
