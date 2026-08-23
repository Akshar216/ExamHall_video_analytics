"""
Visual Analytics Dashboard Generator (HTML).
Generates an interactive, standalone HTML inspection report for the 8-stage pipeline,
allowing the user to scrub frames, inspect motion/ROIs/DETR/SAM 2 segmentation masks,
view reclassification decisions (chit vs phone), and examine incident risk analytics.
"""

import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


def generate_html_dashboard(
    output_dir: Path,
    video_id: str,
    s1_summary: Dict[str, Any],
    s2_summary: Dict[str, Any],
    s3_summary: Dict[str, Any],
    s4_summary: Dict[str, Any],
    s5_summary: Dict[str, Any],
    s6_summary: Dict[str, Any],
    s7_summary: Dict[str, Any],
    s8_summary: Dict[str, Any],
    incidents: List[Dict[str, Any]],
    reclassifications: List[Dict[str, Any]],
    sam2_records: List[Dict[str, Any]],
) -> Path:
    """Generate a rich standalone HTML dashboard."""
    output_dir.mkdir(parents=True, exist_ok=True)
    dashboard_path = output_dir / f"{video_id}_dashboard.html"

    # Prepare JSON payloads for the frontend
    pipeline_data = {
        "video_id": video_id,
        "s1": s1_summary,
        "s2": s2_summary,
        "s3": s3_summary,
        "s4": s4_summary,
        "s5": s5_summary,
        "s6": s6_summary,
        "s7": s7_summary,
        "s8": s8_summary,
        "incidents": incidents,
        "reclassifications": reclassifications,
        "sam2_frames": sam2_records,
    }

    data_json_str = json.dumps(pipeline_data, indent=2)

    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Exam Hall Video Analytics | Pipeline Dashboard - {video_id}</title>
  <style>
    :root {{
      --bg-primary: #0f172a;
      --bg-secondary: #1e293b;
      --bg-card: #334155;
      --accent-blue: #38bdf8;
      --accent-purple: #a855f7;
      --accent-red: #ef4444;
      --accent-orange: #f97316;
      --accent-green: #22c55e;
      --text-main: #f8fafc;
      --text-muted: #94a3b8;
      --border-color: #475569;
    }}
    * {{
      box-sizing: border-box;
      margin: 0;
      padding: 0;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    }}
    body {{
      background-color: var(--bg-primary);
      color: var(--text-main);
      padding: 24px;
      min-height: 100vh;
    }}
    .container {{
      max-width: 1400px;
      margin: 0 auto;
    }}
    header {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      padding-bottom: 20px;
      border-bottom: 1px solid var(--border-color);
      margin-bottom: 24px;
    }}
    .title-group h1 {{
      font-size: 1.8rem;
      font-weight: 700;
      background: linear-gradient(135deg, var(--accent-blue), var(--accent-purple));
      -webkit-background-clip: text;
      -webkit-text-fill-color: transparent;
    }}
    .title-group p {{
      color: var(--text-muted);
      font-size: 0.9rem;
      margin-top: 4px;
    }}
    .risk-badge-header {{
      padding: 8px 18px;
      border-radius: 9999px;
      font-weight: 700;
      font-size: 0.95rem;
      display: flex;
      align-items: center;
      gap: 8px;
    }}
    .badge-critical {{ background: rgba(239, 68, 68, 0.2); color: #f87171; border: 1px solid #ef4444; }}
    .badge-high {{ background: rgba(249, 115, 22, 0.2); color: #fb923c; border: 1px solid #f97316; }}
    .badge-medium {{ background: rgba(234, 179, 8, 0.2); color: #facc15; border: 1px solid #eab308; }}
    .badge-low {{ background: rgba(34, 197, 94, 0.2); color: #4ade80; border: 1px solid #22c55e; }}

    /* KPI Summary Cards */
    .kpi-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
      gap: 16px;
      margin-bottom: 24px;
    }}
    .kpi-card {{
      background: var(--bg-secondary);
      border: 1px solid var(--border-color);
      border-radius: 12px;
      padding: 16px;
    }}
    .kpi-title {{
      font-size: 0.8rem;
      color: var(--text-muted);
      text-transform: uppercase;
      letter-spacing: 0.05em;
    }}
    .kpi-value {{
      font-size: 1.6rem;
      font-weight: 700;
      margin-top: 6px;
      color: var(--text-main);
    }}
    .kpi-sub {{
      font-size: 0.75rem;
      color: var(--accent-blue);
      margin-top: 4px;
    }}

    /* Main Content Layout */
    .main-grid {{
      display: grid;
      grid-template-columns: 2fr 1fr;
      gap: 24px;
    }}

    .viewer-panel {{
      background: var(--bg-secondary);
      border: 1px solid var(--border-color);
      border-radius: 12px;
      padding: 20px;
    }}

    .panel-header {{
      font-size: 1.1rem;
      font-weight: 600;
      margin-bottom: 16px;
      display: flex;
      justify-content: space-between;
      align-items: center;
    }}

    /* Stage Steps Tabs */
    .stage-tabs {{
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin-bottom: 16px;
    }}
    .stage-tab {{
      padding: 8px 14px;
      border-radius: 8px;
      background: var(--bg-card);
      color: var(--text-muted);
      cursor: pointer;
      font-size: 0.85rem;
      font-weight: 500;
      border: 1px solid transparent;
      transition: all 0.2s;
    }}
    .stage-tab:hover {{
      background: #475569;
      color: var(--text-main);
    }}
    .stage-tab.active {{
      background: var(--accent-blue);
      color: #0f172a;
      font-weight: 700;
    }}

    /* Frame Display Box */
    .frame-viewer-box {{
      width: 100%;
      height: 480px;
      background: #000;
      border-radius: 8px;
      overflow: hidden;
      position: relative;
      display: flex;
      align-items: center;
      justify-content: center;
    }}
    .frame-viewer-box img {{
      max-width: 100%;
      max-height: 100%;
      object-fit: contain;
    }}
    .frame-overlay-badge {{
      position: absolute;
      top: 12px;
      left: 12px;
      background: rgba(0, 0, 0, 0.75);
      backdrop-filter: blur(4px);
      padding: 6px 12px;
      border-radius: 6px;
      font-size: 0.8rem;
      border: 1px solid rgba(255, 255, 255, 0.2);
    }}

    /* Scrubber Controls */
    .scrubber-controls {{
      margin-top: 16px;
      display: flex;
      flex-direction: column;
      gap: 10px;
    }}
    .slider-row {{
      display: flex;
      align-items: center;
      gap: 12px;
    }}
    .slider-row input[type="range"] {{
      flex: 1;
      accent-color: var(--accent-blue);
      cursor: pointer;
    }}
    .btn-row {{
      display: flex;
      gap: 10px;
      align-items: center;
    }}
    button.btn {{
      padding: 8px 16px;
      background: var(--bg-card);
      border: 1px solid var(--border-color);
      color: var(--text-main);
      border-radius: 6px;
      cursor: pointer;
      font-weight: 600;
      transition: 0.2s;
    }}
    button.btn:hover {{
      background: var(--accent-blue);
      color: #0f172a;
    }}

    /* Right Sidebar: Alerts & Reclassifications */
    .sidebar-panel {{
      display: flex;
      flex-direction: column;
      gap: 20px;
    }}
    .alert-card {{
      background: var(--bg-secondary);
      border: 1px solid var(--border-color);
      border-radius: 12px;
      padding: 16px;
    }}
    .alert-list {{
      display: flex;
      flex-direction: column;
      gap: 12px;
      max-height: 480px;
      overflow-y: auto;
      margin-top: 12px;
    }}
    .incident-item {{
      background: var(--bg-card);
      border-radius: 8px;
      padding: 12px;
      border-left: 4px solid var(--accent-red);
      cursor: pointer;
      transition: transform 0.15s;
    }}
    .incident-item:hover {{
      transform: translateX(4px);
    }}
    .incident-header {{
      display: flex;
      justify-content: space-between;
      font-size: 0.85rem;
      font-weight: 700;
    }}
    .incident-desc {{
      font-size: 0.8rem;
      color: var(--text-muted);
      margin-top: 4px;
    }}
    .reclass-tag {{
      display: inline-block;
      margin-top: 6px;
      font-size: 0.75rem;
      background: rgba(168, 85, 247, 0.2);
      color: #c084fc;
      padding: 2px 8px;
      border-radius: 4px;
      border: 1px solid #a855f7;
    }}
  </style>
</head>
<body>
  <div class="container">
    <header>
      <div class="title-group">
        <h1>Exam Hall Video Analytics Pipeline</h1>
        <p>Video ID: <strong>{video_id}</strong> | Multi-Stage Automated Inspection (Stages 1 through 8)</p>
      </div>
      <div class="risk-badge-header badge-{'critical' if s7_summary.get('overall_hall_integrity_risk_score', 0) >= 80 else 'high' if s7_summary.get('overall_hall_integrity_risk_score', 0) >= 60 else 'medium' if s7_summary.get('overall_hall_integrity_risk_score', 0) >= 40 else 'low'}">
        <span>EXAM HALL STATUS: {s7_summary.get('hall_risk_severity', 'CLEAR')}</span>
        <span>({s7_summary.get('overall_hall_integrity_risk_score', 0):.0f}/100)</span>
      </div>
    </header>

    <!-- KPI Grid -->
    <div class="kpi-grid">
      <div class="kpi-card">
        <div class="kpi-title">Stage 1: Frames Extracted</div>
        <div class="kpi-value">{s1_summary.get('extracted_frames_count', s1_summary.get('total_video_frames', 'N/A'))}</div>
        <div class="kpi-sub">FPS: {s1_summary.get('extracted_fps', 2.0):.1f}</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-title">Stage 4: Candidate ROIs</div>
        <div class="kpi-value">{s4_summary.get('total_rois_generated', 0)}</div>
        <div class="kpi-sub">Across {s4_summary.get('frames_with_rois', 0)} frames</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-title">Stage 5: RF-DETR Model</div>
        <div class="kpi-value">{s5_summary.get('checkpoint_used', 'Epoch 44')}</div>
        <div class="kpi-sub">{s5_summary.get('total_suspicious_items_detected', 0)} candidate objects</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-title">Stage 6: SAM 2 Reclassified</div>
        <div class="kpi-value" style="color: var(--accent-purple);">{s6_summary.get('total_reclassifications', 0)}</div>
        <div class="kpi-sub">Chit &harr; Phone verified</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-title">Stage 7: Incidents Tracked</div>
        <div class="kpi-value" style="color: var(--accent-red);">{s7_summary.get('total_incidents_detected', 0)}</div>
        <div class="kpi-sub">Peak Risk: {s7_summary.get('overall_hall_integrity_risk_score', 0):.0f}%</div>
      </div>
    </div>

    <!-- Main Content -->
    <div class="main-grid">
      <!-- Left Panel: Interactive Visualizer -->
      <div class="viewer-panel">
        <div class="panel-header">
          <span>Multi-Stage Frame Inspection</span>
          <span id="frame-counter-label" style="color: var(--accent-blue); font-size: 0.9rem;">Frame 0 / Time 0.00s</span>
        </div>

        <div class="stage-tabs">
          <div class="stage-tab" onclick="switchStage('01_preprocessing')">Stage 1: Preprocessing</div>
          <div class="stage-tab" onclick="switchStage('04_roi_generation')">Stage 4: ROIs</div>
          <div class="stage-tab" onclick="switchStage('05_rf_detr')">Stage 5: RF-DETR (Epoch 44)</div>
          <div class="stage-tab" onclick="switchStage('06_sam2')">Stage 6: SAM 2 Masks</div>
          <div class="stage-tab active" onclick="switchStage('08_segmentation')">Stage 8: Unified Analytics HUD</div>
        </div>

        <div class="frame-viewer-box">
          <img id="main-frame-img" src="" alt="Frame Image">
          <div class="frame-overlay-badge" id="frame-badge">Stage 8: Unified Analytics HUD</div>
        </div>

        <div class="scrubber-controls">
          <div class="slider-row">
            <input type="range" id="frame-slider" min="0" max="0" value="0" oninput="onSliderChange(this.value)">
          </div>
          <div class="btn-row">
            <button class="btn" onclick="prevFrame()">&larr; Prev</button>
            <button class="btn" id="play-btn" onclick="togglePlay()">Play &#9658;</button>
            <button class="btn" onclick="nextFrame()">Next &rarr;</button>
            <span id="detection-info" style="font-size: 0.85rem; color: var(--text-muted); margin-left: auto;"></span>
          </div>
        </div>
      </div>

      <!-- Right Panel: Cheating Incidents & SAM 2 Reclassifications -->
      <div class="sidebar-panel">
        <div class="alert-card">
          <div class="panel-header" style="color: var(--accent-red);">
            <span>Cheating Events Timeline ({len(incidents)})</span>
          </div>
          <div class="alert-list">
            {"".join([f'''
            <div class="incident-item" onclick="jumpToFrame({inc.get('keyframe_number', 0)})">
              <div class="incident-header">
                <span>{inc.get('incident_type')}</span>
                <span style="color: var(--accent-red);">{inc.get('severity')} ({inc.get('risk_score')}%)</span>
              </div>
              <div class="incident-desc">{inc.get('description')}</div>
              <div style="font-size: 0.75rem; color: var(--accent-blue); margin-top: 4px;">
                Time: {inc.get('start_timestamp_sec')}s - {inc.get('end_timestamp_sec')}s | Keyframe #{inc.get('keyframe_number')}
              </div>
              {f"<span class='reclass-tag'>SAM 2 Verified: was {inc.get('reclassified_from')}</span>" if inc.get('reclassified_from') else ""}
            </div>
            ''' for inc in incidents]) if incidents else "<p style='color: var(--text-muted); font-size: 0.85rem;'>No cheating incidents detected. Examination hall clear.</p>"}
          </div>
        </div>

        <div class="alert-card">
          <div class="panel-header" style="color: var(--accent-purple);">
            <span>SAM 2 Pixel Verification Log</span>
          </div>
          <div class="alert-list">
            {"".join([f'''
            <div class="incident-item" style="border-left-color: var(--accent-purple);" onclick="jumpToFrame({r.get('frame_number', 0)})">
              <div class="incident-header">
                <span>RECLASSIFICATION</span>
                <span style="color: #c084fc;">#{r.get('frame_number')} ({r.get('timestamp_sec')}s)</span>
              </div>
              <div class="incident-desc">{r.get('reason')}</div>
              <div class="reclass-tag">{r.get('original_class')} &rarr; {r.get('verified_class')}</div>
            </div>
            ''' for r in reclassifications]) if reclassifications else "<p style='color: var(--text-muted); font-size: 0.85rem;'>All DETR detected pixel signatures were confirmed as authentic.</p>"}
          </div>
        </div>
      </div>
    </div>
  </div>

  <script>
    const data = {data_json_str};
    let currentStage = '08_segmentation';
    let currentFrameIdx = 0;
    let isPlaying = false;
    let playInterval = null;

    const frames = data.sam2_frames || [];
    const slider = document.getElementById('frame-slider');
    const counterLabel = document.getElementById('frame-counter-label');
    const frameImg = document.getElementById('main-frame-img');
    const frameBadge = document.getElementById('frame-badge');
    const detectionInfo = document.getElementById('detection-info');

    if (frames.length > 0) {{
      slider.max = frames.length - 1;
    }}

    function switchStage(stage) {{
      currentStage = stage;
      document.querySelectorAll('.stage-tab').forEach(el => el.classList.remove('active'));
      event.target.classList.add('active');
      frameBadge.innerText = event.target.innerText;
      updateFrame();
    }}

    function updateFrame() {{
      if (frames.length === 0) return;
      const rec = frames[currentFrameIdx];
      const fNum = rec.frame_number;
      const tSec = rec.timestamp;

      counterLabel.innerText = `Frame #${{fNum}} | Time ${{tSec.toFixed(2)}}s`;
      slider.value = currentFrameIdx;

      // Update image source based on stage
      let imgPath = '';
      const fStr = String(fNum).padStart(6, '0');
      if (currentStage === '01_preprocessing') {{
        imgPath = `../01_preprocessing/${{data.video_id}}/frames/frame_${{fStr}}.jpg`;
      }} else if (currentStage === '04_roi_generation') {{
        imgPath = `../04_roi_generation/${{data.video_id}}/annotated_rois/roi_${{fStr}}.jpg`;
      }} else if (currentStage === '05_rf_detr') {{
        imgPath = `../05_rf_detr/${{data.video_id}}/detections/det_${{fStr}}.jpg`;
      }} else if (currentStage === '06_sam2') {{
        imgPath = `../06_sam2/${{data.video_id}}/segmented_frames/sam2_${{fStr}}.jpg`;
      }} else {{
        imgPath = `../08_segmentation/${{data.video_id}}/analytics_frames/analytics_${{fStr}}.jpg`;
      }}
      frameImg.src = imgPath;

      // Show verified detections count
      const dets = rec.verified_detections || [];
      if (dets.length > 0) {{
        const names = dets.map(d => `${{d.class_name}} (${{(d.confidence*100).toFixed(0)}}%)`).join(', ');
        detectionInfo.innerText = `Detections: ${{names}}`;
      }} else {{
        detectionInfo.innerText = `No active detections on this frame`;
      }}
    }}

    function onSliderChange(val) {{
      currentFrameIdx = parseInt(val);
      updateFrame();
    }}

    function prevFrame() {{
      if (currentFrameIdx > 0) {{
        currentFrameIdx--;
        updateFrame();
      }}
    }}

    function nextFrame() {{
      if (currentFrameIdx < frames.length - 1) {{
        currentFrameIdx++;
        updateFrame();
      }}
    }}

    function jumpToFrame(fNum) {{
      const idx = frames.findIndex(f => f.frame_number === fNum);
      if (idx !== -1) {{
        currentFrameIdx = idx;
        updateFrame();
      }}
    }}

    function togglePlay() {{
      const btn = document.getElementById('play-btn');
      if (isPlaying) {{
        clearInterval(playInterval);
        isPlaying = false;
        btn.innerText = 'Play \u25BA';
      }} else {{
        isPlaying = true;
        btn.innerText = 'Pause \u23F8';
        playInterval = setInterval(() => {{
          if (currentFrameIdx < frames.length - 1) {{
            currentFrameIdx++;
            updateFrame();
          }} else {{
            currentFrameIdx = 0;
            updateFrame();
          }}
        }}, 500);
      }}
    }}

    // Init first frame
    updateFrame();
  </script>
</body>
</html>
"""

    with open(dashboard_path, "w", encoding="utf-8") as f:
        f.write(html_content)

    logger.info(f"Generated HTML Inspection Dashboard: {dashboard_path.resolve()}")
    return dashboard_path
