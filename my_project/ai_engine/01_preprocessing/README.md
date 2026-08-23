# 01_preprocessing: Video Preprocessing & Frame Extraction

The **`01_preprocessing`** module serves as **Stage 1** of the offline Exam Hall CCTV Video Analytics pipeline. It transforms raw offline CCTV video footage into an organized stream of extracted frames with preserved temporal, spatial, and frame-indexing metadata.

---

## 1. Responsibilities & Guarantees

- **Non-Destructive:** The source recorded video file is never altered or modified.
- **Configurable Frame Rate:** Decouples high-FPS CCTV streams into a target sampling frequency (e.g. 2.0 FPS, 5.0 FPS, or native rate) to optimize downstream compute.
- **Strict Metadata Preservation:** Every extracted frame retains its exact 0-indexed position in the source video (`frame_number`), source timestamp in seconds (`timestamp`), and original pixel dimensions (`width`, `height`).
- **Resumable Extraction:** Automatically tracks previously extracted frames and metadata to avoid redundant extraction work on long exam videos.
- **Color Integrity:** Manages OpenCV BGR/RGB channels correctly without corrupting pixel colors.
- **Optional Enhancements:** Provides configurable CLAHE (contrast enhancement) or aspect-ratio-preserving max dimension downscaling.

---

## 2. Directory Structure

```
ai_engine/01_preprocessing/
├── __init__.py               # Exports VideoPreprocessor, FrameExtractor, PreprocessingConfig, FrameMetadata
├── config.py                 # Dataclass PreprocessingConfig with sampling, format, and enhancement options
├── frame_extractor.py        # Core extraction engine with OpenCV decoder, resume logic, and metadata builder
├── video_preprocessor.py     # High-level orchestrator and CLI entrypoint for single/batch processing
├── validate_images.py        # Dataset validation tool verifying image readability and metadata integrity
├── inspect_dataset.py        # Legacy inspect & CSV export utility
├── visualize_images.py       # Video header and stream properties inspector
└── README.md                 # Module documentation
```

---

## 3. Output Format

For an input video `exam_hall_01.mp4`, extraction creates:

```
outputs/01_preprocessing/exam_hall_01/
├── frames/
│   ├── frame_000000.jpg
│   ├── frame_000015.jpg
│   ├── frame_000030.jpg
│   └── ...
├── frame_metadata.json       # Array of frame metadata records (consumed by 02_motion_detection)
└── video_summary.json        # Video properties, sampling interval, and extraction stats
```

### `frame_metadata.json` Schema:
```json
[
  {
    "video_id": "exam_hall_01",
    "frame_number": 0,
    "timestamp": 0.0,
    "width": 1920,
    "height": 1080,
    "file": "frames/frame_000000.jpg"
  },
  {
    "video_id": "exam_hall_01",
    "frame_number": 15,
    "timestamp": 0.5,
    "width": 1920,
    "height": 1080,
    "file": "frames/frame_000015.jpg"
  }
]
```

---

## 4. Usage

### Python API
```python
from ai_engine.01_preprocessing import PreprocessingConfig, VideoPreprocessor

# Configure extraction settings
config = PreprocessingConfig(
    target_fps=2.0,           # Sample at 2 frames per second
    jpeg_quality=95,          # High JPEG quality
    apply_clahe=False,        # Keep original natural lighting
    resume=True               # Skip already extracted frames if re-run
)

# Initialize preprocessor
preprocessor = VideoPreprocessor(config=config)

# Process a single video
frames, summary = preprocessor.process_video(
    video_path="media/uploads/exam_01.mp4",
    output_dir="outputs/01_preprocessing/exam_01"
)

print(f"Extracted {len(frames)} frames. Summary: {summary}")
```

### Command Line Interface (CLI)
```bash
# Process a single video at 2 FPS
python -m ai_engine.01_preprocessing.video_preprocessor --video media/uploads/exam_01.mp4 --fps 2.0 --output outputs/01_preprocessing/exam_01

# Process an entire folder of CCTV recordings in batch
python -m ai_engine.01_preprocessing.video_preprocessor --dir media/uploads --fps 2.0 --output outputs/01_preprocessing

# Validate extracted frames and metadata
python -m ai_engine.01_preprocessing.validate_images --output-dir outputs/01_preprocessing/exam_01
```
