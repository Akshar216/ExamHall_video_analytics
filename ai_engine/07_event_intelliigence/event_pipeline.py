"""
Event Intelligence Pipeline Runner (Stage 7).
Takes Stage 6 SAM 2 verified detections and produces cheating event incident timelines.
"""

import json
import logging
import time
from dataclasses import asdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from .config import EventIntelligenceConfig
from .event_analyzer import CheatingIncident, EventAnalyzer

logger = logging.getLogger(__name__)


def run_event_intelligence_stage(
    sam2_dir: Path,
    output_dir: Path,
    video_id: str,
    motion_estimation_dir: Optional[Path] = None,
    config: Optional[EventIntelligenceConfig] = None,
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """Run Stage 7 Event Intelligence analysis on a video output directory."""
    cfg = config or EventIntelligenceConfig()
    analyzer = EventAnalyzer(config=cfg)

    sam2_json = sam2_dir / "sam2_segmentation.json"
    if not sam2_json.exists():
        raise FileNotFoundError(f"Missing SAM 2 segmentation records: {sam2_json}")

    with open(sam2_json, "r", encoding="utf-8") as f:
        sam2_records = json.load(f)

    motion_records = None
    if motion_estimation_dir and (motion_estimation_dir / "motion_estimation.json").exists():
        with open(motion_estimation_dir / "motion_estimation.json", "r", encoding="utf-8") as f:
            motion_records = json.load(f)

    output_dir.mkdir(parents=True, exist_ok=True)
    start_time = time.time()

    logger.info(f"Stage 7 Event Intelligence: Tracking cheating anomalies for video '{video_id}'...")
    incidents, summary = analyzer.analyze_sequence(sam2_records, motion_records)

    elapsed = time.time() - start_time
    summary["video_id"] = video_id
    summary["processing_time_sec"] = round(elapsed, 2)

    # Save output JSON files
    incidents_dict = [asdict(inc) for inc in incidents]
    out_json = output_dir / "event_intelligence.json"
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(incidents_dict, f, indent=2)

    summary_file = output_dir / "events_summary.json"
    with open(summary_file, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    summary["output_json"] = str(out_json.resolve())
    summary["summary_json"] = str(summary_file.resolve())

    logger.info(
        f"Stage 7 Event Intelligence complete: {len(incidents)} incidents identified "
        f"(Hall Severity: {summary['hall_risk_severity']}, Risk Score: {summary['overall_hall_integrity_risk_score']})."
    )
    return incidents_dict, summary
