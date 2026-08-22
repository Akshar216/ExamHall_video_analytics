import cv2
import os
import glob


def get_video_info(video_path):
    cap = cv2.VideoCapture(video_path)

    if not cap.isOpened():
        return None

    fps = cap.get(cv2.CAP_PROP_FPS)
    frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    duration = frame_count / fps if fps > 0 else 0

    cap.release()

    return {
        "filename": os.path.basename(video_path),
        "width": width,
        "height": height,
        "fps": fps,
        "frame_count": frame_count,
        "duration": duration
    }


def main():

    video_dir = "media/uploads"

    video_extensions = [
        "*.mkv",
        "*.mp4",
    ]

    video_files = []

    for extension in video_extensions:
        video_files.extend(
            glob.glob(os.path.join(video_dir, extension))
        )

    if not video_files:
        print("No video files found.")
        return

    print("\n========== VIDEO DATASET ==========\n")

    for video_path in sorted(video_files):

        info = get_video_info(video_path)

        if info is None:
            print(f"Could not open: {video_path}")
            continue

        print(f"Video       : {info['filename']}")
        print(
            f"Resolution  : "
            f"{info['width']} x {info['height']}"
        )
        print(f"FPS         : {info['fps']:.2f}")
        print(f"Frames      : {info['frame_count']}")
        print(
            f"Duration    : "
            f"{info['duration']:.2f} sec "
            f"({info['duration']/60:.2f} min)"
        )

        print("----------------------------------")

    print("\n===================================\n")


if __name__ == "__main__":
    main()