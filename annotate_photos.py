"""Reproduce the offline classification evidence for the supplied still photos."""

import argparse
import json
from pathlib import Path

import cv2
import numpy as np

from review_lamps import classify


def mark_photo(frame, box, state):
    x, y, width, height = box
    marked = frame.copy()
    green = (70, 232, 120)
    cv2.rectangle(marked, (x, y), (x + width - 1, y + height - 1), green, 3)
    cv2.rectangle(marked, (x, y - 35), (x + 295, y - 2), (25, 25, 25), -1)
    cv2.putText(marked, state, (x + 9, y - 11), cv2.FONT_HERSHEY_SIMPLEX,
                0.72, green, 2, cv2.LINE_AA)
    return marked


def video_caption(frame, caption):
    image = frame.copy()
    cv2.rectangle(image, (0, 0), (image.shape[1], 68), (29, 26, 24), -1)
    cv2.putText(image, caption, (24, 43), cv2.FONT_HERSHEY_SIMPLEX,
                0.82, (247, 247, 247), 2, cv2.LINE_AA)
    return image


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=Path("results"))
    parser.add_argument("--video", action="store_true", help="also render an offline demonstration MP4")
    args = parser.parse_args()

    root = Path(__file__).resolve().parent
    samples = json.loads((root / "samples.json").read_text(encoding="utf-8"))
    args.output_dir.mkdir(parents=True, exist_ok=True)
    clips = []
    correct = 0

    for sample in samples:
        name = sample["file"]
        frame = cv2.imdecode(np.frombuffer((root / "samples" / name).read_bytes(), dtype=np.uint8),
                             cv2.IMREAD_COLOR)
        if frame is None:
            parser.error(f"Cannot decode sample {name}")

        x, y, width, height = sample["box"]
        photo_height, photo_width = frame.shape[:2]
        if min(x, y) < 0 or min(width, height) < 1 or x + width > photo_width or y + height > photo_height:
            parser.error(f"Crop extends outside sample {name}")

        state = classify(frame[y:y + height, x:x + width], screen_blue=True)
        correct += state == sample["expected"]
        print(f"{name}: expected {sample['expected']} / predicted {state}")
        marked = mark_photo(frame, sample["box"], state)
        ok, encoded = cv2.imencode(".png", marked)
        if not ok:
            parser.error(f"Cannot encode the annotated image for {name}")
        (args.output_dir / name).write_bytes(encoded.tobytes())
        if args.video:
            clips.append((name, frame, marked))

    count = len(samples)
    print(f"Matched {correct}/{count}")
    if args.video and clips:
        output = args.output_dir / "q1_offline_demo.mp4"
        writer = cv2.VideoWriter(str(output), cv2.VideoWriter_fourcc(*"mp4v"), 15, (1280, 720))
        if not writer.isOpened():
            parser.error(f"Cannot create video {output}")
        try:
            for name, frame, marked in clips:
                raw = video_caption(frame, f"Input photo: {name} | Phone screen photographed by USB camera")
                result = video_caption(marked, f"Result: {name} | State classified inside the manual crop")
                for _ in range(12):
                    writer.write(raw)
                for _ in range(23):
                    writer.write(result)
        finally:
            writer.release()
    return 0 if correct == count else 1


if __name__ == "__main__":
    raise SystemExit(main())
