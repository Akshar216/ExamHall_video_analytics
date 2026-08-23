import cv2
import os
import csv


VIDEO_DIR = "media/uploads"
OUTPUT_DIR = "media/frames/raw"

SAMPLE_FPS = 2


def extract_video(video_path):

    video_name = os.path.splitext(
        os.path.basename(video_path)
    )[0]

    output_dir = os.path.join(
        OUTPUT_DIR,
        video_name
    )

    os.makedirs(output_dir, exist_ok=True)

    cap = cv2.VideoCapture(video_path)

    if not cap.isOpened():
        print(f"[ERROR] Could not open: {video_name}")
        return

    fps = cap.get(cv2.CAP_PROP_FPS)
    expected_frames = int(
        cap.get(cv2.CAP_PROP_FRAME_COUNT)
    )

    if fps <= 0:
        print(f"[ERROR] Invalid FPS: {video_name}")
        cap.release()
        return

    frame_interval = max(
        1,
        round(fps / SAMPLE_FPS)
    )

    frame_number = 0
    saved_count = 0

    metadata = []

    while True:

        ret, frame = cap.read()

        if not ret:
            break

        if frame_number % frame_interval == 0:

            timestamp = frame_number / fps

            filename = (
                f"{video_name}_"
                f"frame_{saved_count:06d}.jpg"
            )

            output_path = os.path.join(
                output_dir,
                filename
            )

            success = cv2.imwrite(
                output_path,
                frame,
                [cv2.IMWRITE_JPEG_QUALITY, 95]
            )

            if success:

                metadata.append({
                    "video": video_name,
                    "frame_number": frame_number,
                    "timestamp_seconds": round(
                        timestamp,
                        3
                    ),
                    "filename": filename,
                    "width": frame.shape[1],
                    "height": frame.shape[0]
                })

                saved_count += 1

        frame_number += 1

    cap.release()

    metadata_path = os.path.join(
        output_dir,
        "metadata.csv"
    )

    with open(
        metadata_path,
        "w",
        newline="",
        encoding="utf-8"
    ) as f:

        writer = csv.DictWriter(
            f,
            fieldnames=[
                "video",
                "frame_number",
                "timestamp_seconds",
                "filename",
                "width",
                "height"
            ]
        )

        writer.writeheader()
        writer.writerows(metadata)

    status = "OK"

    if frame_number < expected_frames:
        status = "PARTIAL / DECODING STOPPED"

    print(
        f"[{status}] {video_name}: "
        f"{saved_count} frames | "
        f"decoded {frame_number}/{expected_frames}"
    )


def main():

    os.makedirs(
        OUTPUT_DIR,
        exist_ok=True
    )

    video_files = []

    for filename in os.listdir(VIDEO_DIR):

        extension = os.path.splitext(
            filename
        )[1].lower()

        if extension in [".mkv", ".mp4"]:

            video_files.append(
                os.path.join(
                    VIDEO_DIR,
                    filename
                )
            )

    video_files.sort()

    if not video_files:
        print("No videos found.")
        return

    print("\n================================")
    print("       FRAME EXTRACTION")
    print("================================")
    print(f"Videos found : {len(video_files)}")
    print(f"Sampling FPS : {SAMPLE_FPS}")
    print("================================\n")

    for video_path in video_files:
        extract_video(video_path)

    print("\nFrame extraction completed.\n")


if __name__ == "__main__":
    main()