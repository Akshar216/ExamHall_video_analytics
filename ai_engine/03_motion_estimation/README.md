# 03_motion_estimation: Optical Flow & Motion Vector Estimation

The **`03_motion_estimation`** module serves as **Stage 3** of the offline Exam Hall CCTV Video Analytics pipeline. It combines preprocessed video frames from `01_preprocessing` with candidate motion bounding boxes from `02_motion_detection` to estimate inter-frame velocity vectors, determine direction/magnitude, and prune unstable or static noise.

---

## 1. Responsibilities & Guarantees

- **Optical Flow Computation:** Employs dense optical flow (`DIS` - Dense Inverse Search or `Farneback`) to measure per-pixel motion displacement $(v_x, v_y)$.
- **Direction & Magnitude Profiling:** Quantifies the velocity vector $(v_x, v_y)$, speed (magnitude in px/frame), and orientation angle ($0^\circ-360^\circ$) for moving entities.
- **Spurious Noise & False-Positive Pruning:** Eliminates background subtraction regions that exhibit negligible optical flow magnitude (e.g. static shadows, fluorescent flicker).
- **Representative Vector Grid Sampling:** Uniformly extracts representative motion vectors across a configurable grid within active regions to produce compact, actionable downstream metadata.
- **Coordinate Integrity:** Preserves original $(X, Y)$ coordinate space mapping without altering original frame dimensions.

---

## 2. Directory Structure

```
ai_engine/03_motion_estimation/
├── __init__.py                # Exports MotionEstimator, MotionEstimationConfig, MotionEstimationResult, MotionVector
├── config.py                  # MotionEstimationConfig dataclass
├── motion_estimator.py        # Optical flow engine & vector analysis logic
├── estimation_pipeline.py     # CLI execution entrypoint
├── test_motion_estimation.py  # Unit and integration test suite
└── README.md                  # Module documentation
```

---

## 3. Output Format

For an input dataset with preprocessed frames and Stage 2 motion regions:

```
outputs/03_motion_estimation/exam_01/
├── motion_estimation.json     # Array of motion estimation records (consumed by 04_roi_generation)
└── motion_estimation_summary.json # Vector counts, validated region statistics, and config
```

### `motion_estimation.json` Schema:
```json
[
  {
    "frame_number": 0,
    "timestamp": 0.0,
    "motion_regions": [],
    "motion_vectors": []
  },
  {
    "frame_number": 15,
    "timestamp": 0.5,
    "motion_regions": [
      [280, 200, 450, 460]
    ],
    "motion_vectors": [
      {
        "x": 320,
        "y": 240,
        "vx": 4.12,
        "vy": -0.85,
        "magnitude": 4.21,
        "angle_deg": 348.3
      }
    ],
    "mean_velocity": [3.95, -0.72]
  }
]
```

---

## 4. Usage

### Python API
```python
from ai_engine.03_motion_estimation import MotionEstimationConfig, MotionEstimator

config = MotionEstimationConfig(
    method="DIS",
    min_magnitude_threshold=0.8,
    vector_grid_step=16
)

estimator = MotionEstimator(config=config)
results, summary = estimator.process_sequence(
    preprocessing_dir="outputs/01_preprocessing/exam_01",
    motion_detection_dir="outputs/02_motion_detection/exam_01",
    output_dir="outputs/03_motion_estimation/exam_01"
)
```

### Command Line Interface (CLI)
```bash
python ai_engine/03_motion_estimation/estimation_pipeline.py \
    --prep-dir outputs/01_preprocessing/exam_01 \
    --motion-dir outputs/02_motion_detection/exam_01 \
    --output outputs/03_motion_estimation/exam_01 \
    --method DIS \
    --min-magnitude 0.8
```
