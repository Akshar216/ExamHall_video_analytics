import os
import subprocess
import json
import logging
from typing import Dict, Any, Tuple

logger = logging.getLogger(__name__)


class VideoMetadataService:
    """
    Service to extract metadata from video files offline using ffprobe / safe header parsing.
    Provides graceful fallbacks if ffprobe is not installed on the offline host.
    """
    @staticmethod
    def extract_metadata(video_path: str) -> Dict[str, Any]:
        """
        Extracts duration, resolution, fps, bitrate, total_frames from video file.
        """
        if not os.path.exists(video_path):
            return {
                'duration': 0.0,
                'resolution': '1920x1080',
                'fps': 30.0,
                'total_frames': 0,
                'codec': 'unknown',
            }

        # Attempt extraction via ffprobe if installed
        try:
            cmd = [
                'ffprobe',
                '-v', 'error',
                '-select_streams', 'v:0',
                '-show_entries', 'stream=width,height,r_frame_rate,duration,nb_frames,codec_name:format=duration,size,bit_rate',
                '-of', 'json',
                video_path
            ]
            result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=10)
            if result.returncode == 0:
                data = json.loads(result.stdout)
                streams = data.get('streams', [{}])
                fmt = data.get('format', {})
                stream = streams[0] if streams else {}

                width = stream.get('width', 1920)
                height = stream.get('height', 1080)
                resolution = f"{width}x{height}"

                # Calculate FPS from fraction (e.g., '30/1' or '29.97')
                fps_str = stream.get('r_frame_rate', '30/1')
                fps = 30.0
                if '/' in fps_str:
                    num, den = fps_str.split('/')
                    if float(den) > 0:
                        fps = round(float(num) / float(den), 2)
                elif fps_str:
                    fps = float(fps_str)

                # Duration
                duration = 0.0
                if 'duration' in fmt:
                    duration = round(float(fmt['duration']), 2)
                elif 'duration' in stream:
                    duration = round(float(stream['duration']), 2)

                # Total frames
                nb_frames = stream.get('nb_frames')
                total_frames = int(nb_frames) if nb_frames else int(duration * fps)

                return {
                    'duration': duration,
                    'resolution': resolution,
                    'fps': fps,
                    'total_frames': total_frames,
                    'codec': stream.get('codec_name', 'h264'),
                    'bitrate': fmt.get('bit_rate'),
                }
        except Exception as e:
            logger.debug(f"ffprobe metadata extraction not available or failed: {e}. Using fallback estimator.")

        # Fallback estimation based on file size if ffprobe is absent
        try:
            size_bytes = os.path.getsize(video_path)
            # Estimate ~2 Mbps video stream for standard CCTV offline clip
            estimated_duration = round(size_bytes / (250 * 1024), 2)  # ~250 KB/sec
            estimated_duration = max(5.0, min(estimated_duration, 7200.0))  # between 5s and 2hr
            fps = 30.0
            return {
                'duration': estimated_duration,
                'resolution': '1920x1080',
                'fps': fps,
                'total_frames': int(estimated_duration * fps),
                'codec': 'h264',
            }
        except Exception:
            return {
                'duration': 60.0,
                'resolution': '1920x1080',
                'fps': 30.0,
                'total_frames': 1800,
                'codec': 'h264',
            }
