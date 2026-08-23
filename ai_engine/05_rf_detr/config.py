"""
Configuration for Stage 5: RF-DETR Object Detection.
"""

from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional


@dataclass
class RFDetrConfig:
    """Configuration dataclass for RF-DETR object detector."""

    checkpoint_path: Optional[str] = None
    confidence_threshold: float = 0.20
    device: str = "auto"
    num_classes: int = 5
    patch_size: int = 16
    resolution: int = 512
    use_rois: bool = True
    target_classes: Optional[List[str]] = None
    save_annotated_detections: bool = True

    def get_resolved_checkpoint(self, project_root: Path) -> Path:
        """Resolve checkpoint path, defaulting to best fine-tuned Epoch 44 checkpoint."""
        if self.checkpoint_path:
            p = Path(self.checkpoint_path)
            if p.is_absolute() and p.exists():
                return p
            p_rel = project_root / self.checkpoint_path
            if p_rel.exists():
                return p_rel.resolve()

        # Default to Epoch 44 fine-tuned weights
        default_candidates = [
            project_root / "ai_engine" / "05_rf_detr" / "training_39_chit_only" / "checkpoint_best_ema.pth",
            project_root / "ai_engine" / "05_rf_detr" / "training_chit_10_more" / "checkpoint_best_ema.pth",
            project_root / "ai_engine" / "05_rf_detr" / "checkpoint_39.ckpt",
        ]
        for candidate in default_candidates:
            if candidate.exists():
                return candidate.resolve()

        raise FileNotFoundError(
            f"No valid RF-DETR checkpoint found. Checked: {[str(c) for c in default_candidates]}"
        )
