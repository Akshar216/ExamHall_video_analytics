"""
Annotated Video & Interactive HTML Visualizer Generator for 05_rf_detr stage.
Stitches detected frame images into a playable .mp4 video and generates an interactive HTML viewer.

Usage:
  python ai_engine/05_rf_detr/create_annotated_video.py --video-id test_1
"""

import argparse
import base64
import json
import os
import sys
from pathlib import Path

import cv2

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


def create_annotated_video(video_id: str, fps: float = 4.0):
    det_dir = PROJECT_ROOT / "outputs" / "05_rf_detr" / video_id
    img_dir = det_dir / "detections"
    prep_dir = PROJECT_ROOT / "outputs" / "01_preprocessing" / video_id
    meta_file = prep_dir / "frame_metadata.json"
    det_json_file = det_dir / "detections.json"

    if not det_json_file.exists():
        print(f"[ERROR] Detections file not found: {det_json_file}")
        print("Run detect_objects.py first.")
        sys.exit(1)

    with open(det_json_file, "r", encoding="utf-8") as f:
        records = json.load(f)

    # Filter frames that have annotated images
    img_files = sorted(list(img_dir.glob("det_*.jpg")))
    if not img_files:
        print("[ERROR] No annotated detection images found in:", img_dir)
        sys.exit(1)

    # 1. Compile into MP4 Video
    first_img = cv2.imread(str(img_files[0]))
    h, w = first_img.shape[:2]

    video_out_path = det_dir / f"{video_id}_detected_evidence.mp4"
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    video_writer = cv2.VideoWriter(str(video_out_path), fourcc, fps, (w, h))

    print(f"\nCompiling {len(img_files)} annotated frames into video: {video_out_path.name}...")
    for img_p in img_files:
        frame = cv2.imread(str(img_p))
        if frame is not None:
            video_writer.write(frame)
    video_writer.release()
    print(f"[OK] Video generated successfully: {video_out_path}")

    # 2. Build Interactive HTML Dashboard
    html_out_path = det_dir / "detection_viewer.html"

    with open(det_dir / "detection_summary.json", "r", encoding="utf-8") as f:
        summary = json.load(f)

    with open(det_dir / "suspicious_alerts.json", "r", encoding="utf-8") as f:
        alerts = json.load(f)

    # Prepare top alert cards
    alert_rows_html = ""
    for a in alerts[:50]:  # First 50 alerts in table
        cname = a["class_name"]
        badge_color = "#e53e3e" if cname == "phone" else "#dd6b20" if cname == "chit" else "#38a169"
        alert_rows_html += f"""
        <tr>
            <td><strong>{a['timestamp_sec']}s</strong></td>
            <td>Frame #{a['frame_number']}</td>
            <td><span class="badge" style="background:{badge_color}">{cname.upper()}</span></td>
            <td><strong>{a['confidence']*100:.1f}%</strong></td>
            <td><code>{a['bbox']}</code></td>
        </tr>
        """

    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Exam Hall Video Analytics - Detection Visualizer ({video_id})</title>
    <style>
        :root {{
            --bg: #0f172a;
            --card-bg: #1e293b;
            --text: #f8fafc;
            --text-muted: #94a3b8;
            --primary: #38bdf8;
            --phone: #ef4444;
            --chit: #f97316;
            --person: #22c55e;
            --border: #334155;
        }}
        * {{ box-sizing: border-box; margin: 0; padding: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }}
        body {{ background-color: var(--bg); color: var(--text); padding: 24px; }}
        .header {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 24px; padding-bottom: 16px; border-bottom: 1px solid var(--border); }}
        .header h1 {{ font-size: 24px; font-weight: 700; color: var(--primary); }}
        .stats-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 16px; margin-bottom: 24px; }}
        .stat-card {{ background: var(--card-bg); padding: 16px 20px; border-radius: 10px; border: 1px solid var(--border); }}
        .stat-label {{ font-size: 13px; color: var(--text-muted); text-transform: uppercase; letter-spacing: 0.5px; }}
        .stat-value {{ font-size: 28px; font-weight: 700; margin-top: 6px; }}
        .main-layout {{ display: grid; grid-template-columns: 2fr 1fr; gap: 24px; }}
        .viewer-card, .table-card {{ background: var(--card-bg); border-radius: 12px; border: 1px solid var(--border); padding: 20px; }}
        .img-container {{ width: 100%; text-align: center; background: #000; border-radius: 8px; overflow: hidden; margin-top: 14px; position: relative; min-height: 420px; display: flex; align-items: center; justify-content: center; }}
        .img-container img {{ max-width: 100%; max-height: 520px; object-fit: contain; }}
        .controls {{ display: flex; align-items: center; gap: 12px; margin-top: 16px; }}
        .slider-control {{ flex: 1; }}
        input[type=range] {{ width: 100%; accent-color: var(--primary); }}
        button {{ background: #334155; color: white; border: none; padding: 8px 16px; border-radius: 6px; cursor: pointer; font-weight: 600; transition: 0.2s; }}
        button:hover {{ background: var(--primary); color: #000; }}
        .badge {{ padding: 3px 8px; border-radius: 4px; font-size: 11px; font-weight: bold; color: white; }}
        table {{ width: 100%; border-collapse: collapse; margin-top: 12px; font-size: 13px; }}
        th, td {{ padding: 10px 12px; text-align: left; border-bottom: 1px solid var(--border); }}
        th {{ color: var(--text-muted); font-size: 11px; text-transform: uppercase; }}
        .scroll-table {{ max-height: 540px; overflow-y: auto; }}
        .legend {{ display: flex; gap: 16px; margin-top: 10px; font-size: 13px; }}
        .legend-item {{ display: flex; align-items: center; gap: 6px; }}
        .dot {{ width: 12px; height: 12px; border-radius: 50%; display: inline-block; }}
    </style>
</head>
<body>
    <div class="header">
        <div>
            <h1>Exam Hall CCTV Analytics — Object Detection Visualizer</h1>
            <p style="color: var(--text-muted); font-size: 14px; margin-top: 4px;">Video: <strong>{video_id}.mkv</strong> | Duration: {summary.get('original_video_duration_sec', 0)}s | Processed in {summary.get('processing_time_sec', 0)}s ({summary.get('processing_fps', 0)} FPS)</p>
        </div>
        <div>
            <span class="badge" style="background: #2563eb; font-size: 13px; padding: 6px 12px;">Model: RF-DETR Base / Small</span>
        </div>
    </div>

    <div class="stats-grid">
        <div class="stat-card">
            <div class="stat-label">Total Frames</div>
            <div class="stat-value">{summary.get('total_frames_processed', 0)}</div>
        </div>
        <div class="stat-card" style="border-color: rgba(239, 68, 68, 0.4);">
            <div class="stat-label" style="color: var(--phone);">Phone Detections</div>
            <div class="stat-value" style="color: var(--phone);">{summary.get('class_counts', {}).get('phone', 0)}</div>
        </div>
        <div class="stat-card" style="border-color: rgba(249, 115, 22, 0.4);">
            <div class="stat-label" style="color: var(--chit);">Chit Detections</div>
            <div class="stat-value" style="color: var(--chit);">{summary.get('class_counts', {}).get('chit', 0)}</div>
        </div>
        <div class="stat-card" style="border-color: rgba(34, 197, 94, 0.4);">
            <div class="stat-label" style="color: var(--person);">Person Detections</div>
            <div class="stat-value" style="color: var(--person);">{summary.get('class_counts', {}).get('person', 0)}</div>
        </div>
        <div class="stat-card">
            <div class="stat-label">Total Suspicious Alerts</div>
            <div class="stat-value" style="color: #facc15;">{summary.get('total_suspicious_items_detected', 0)}</div>
        </div>
    </div>

    <div class="main-layout">
        <div class="viewer-card">
            <div style="display: flex; justify-content: space-between; align-items: center;">
                <h3>Detection Frame Viewer</h3>
                <span id="frameInfo" style="color: var(--primary); font-weight: bold;">Frame 1 of {len(img_files)}</span>
            </div>
            
            <div class="legend">
                <div class="legend-item"><span class="dot" style="background: var(--phone);"></span> Red = Phone</div>
                <div class="legend-item"><span class="dot" style="background: var(--chit);"></span> Orange = Chit (Paper)</div>
                <div class="legend-item"><span class="dot" style="background: var(--person);"></span> Green = Person</div>
            </div>

            <div class="img-container">
                <img id="mainImage" src="detections/{img_files[0].name}" alt="Detection Frame">
            </div>

            <div class="controls">
                <button onclick="prevFrame()">&larr; Prev</button>
                <button onclick="togglePlay()" id="playBtn">&#9658; Play</button>
                <button onclick="nextFrame()">Next &rarr;</button>
                <div class="slider-control">
                    <input type="range" id="frameSlider" min="0" max="{len(img_files)-1}" value="0" oninput="onSlide(this.value)">
                </div>
            </div>
        </div>

        <div class="table-card">
            <h3>Suspicious Alerts Timeline ({len(alerts)} events)</h3>
            <p style="color: var(--text-muted); font-size: 12px; margin-top: 4px;">Click any row to jump directly to that frame</p>
            <div class="scroll-table">
                <table>
                    <thead>
                        <tr>
                            <th>Time</th>
                            <th>Frame</th>
                            <th>Class</th>
                            <th>Conf</th>
                            <th>BBox</th>
                        </tr>
                    </thead>
                    <tbody>
                        {alert_rows_html}
                    </tbody>
                </table>
            </div>
        </div>
    </div>

    <script>
        const imageList = {json.dumps([f"detections/{p.name}" for p in img_files])};
        let currentIndex = 0;
        let isPlaying = false;
        let playInterval = null;

        const mainImage = document.getElementById('mainImage');
        const frameSlider = document.getElementById('frameSlider');
        const frameInfo = document.getElementById('frameInfo');
        const playBtn = document.getElementById('playBtn');

        function updateView() {{
            mainImage.src = imageList[currentIndex];
            frameSlider.value = currentIndex;
            frameInfo.innerText = `Frame ${{currentIndex + 1}} of ${{imageList.length}} (${{imageList[currentIndex].replace('detections/det_', '')}})`;
        }}

        function nextFrame() {{
            if (currentIndex < imageList.length - 1) {{
                currentIndex++;
                updateView();
            }} else if (isPlaying) {{
                togglePlay();
            }}
        }}

        function prevFrame() {{
            if (currentIndex > 0) {{
                currentIndex--;
                updateView();
            }}
        }}

        function onSlide(val) {{
            currentIndex = parseInt(val);
            updateView();
        }}

        function togglePlay() {{
            isPlaying = !isPlaying;
            if (isPlaying) {{
                playBtn.innerHTML = '&#10074;&#10074; Pause';
                playInterval = setInterval(nextFrame, 250);
            }} else {{
                playBtn.innerHTML = '&#9658; Play';
                clearInterval(playInterval);
            }}
        }}

        // Row click jump
        document.querySelectorAll('tbody tr').forEach(row => {{
            row.style.cursor = 'pointer';
            row.addEventListener('click', () => {{
                const fText = row.children[1].innerText.replace('Frame #', '').trim();
                const targetNum = parseInt(fText);
                const targetP = `detections/det_${{String(targetNum).padStart(6, '0')}}.jpg`;
                const idx = imageList.indexOf(targetP);
                if (idx !== -1) {{
                    currentIndex = idx;
                    updateView();
                }}
            }});
        }});
    </script>
</body>
</html>
"""

    with open(html_out_path, "w", encoding="utf-8") as f:
        f.write(html_content)

    print(f"[OK] Interactive HTML visualizer created at: {html_out_path}")
    print("\nVisualizer Assets:")
    print(f"  * Playable Video : {video_out_path.resolve()}")
    print(f"  * Web Dashboard  : {html_out_path.resolve()}")
    print("=" * 65 + "\n")


def main():
    parser = argparse.ArgumentParser(description="Create annotated video and HTML dashboard.")
    parser.add_argument(
        "--video-id",
        type=str,
        default="test_1",
        help="Video ID to visualize (default: test_1).",
    )
    parser.add_argument(
        "--fps",
        type=float,
        default=4.0,
        help="Playback FPS for compiled video (default: 4.0).",
    )
    args = parser.parse_args()

    create_annotated_video(video_id=args.video_id, fps=args.fps)


if __name__ == "__main__":
    main()
