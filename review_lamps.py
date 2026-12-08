"""Classify and label manually cropped indicator panels in still images."""

import argparse
from pathlib import Path

import cv2
import numpy as np


def classify(panel, screen_blue=False):
    if screen_blue:
        blue, green, red = cv2.split(panel.astype(np.int16))
        mask = ((blue - red > 60) & (blue > 140) & (green > 60)).astype(np.uint8)
        kernel = np.ones((3, 3), dtype=np.uint8)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
    else:
        hue, saturation, value = cv2.split(cv2.cvtColor(panel, cv2.COLOR_BGR2HSV))
        lamp_color = ((hue >= 90) & (hue <= 135)) | (hue <= 10) | (hue >= 170)
        mask = (lamp_color & (saturation >= 100) & (value >= 95)).astype(np.uint8)

    _, _, stats, centers = cv2.connectedComponentsWithStats(mask)
    areas = stats[1:, cv2.CC_STAT_AREA]
    minimum_area = max(4, round(mask.size * 0.001), 0.2 * areas.max(initial=0))
    strips = centers[1:][areas >= minimum_area]
    if len(strips) == 4:
        return "Pending (4 lit)"
    if len(strips) == 2:
        center = np.array([(panel.shape[1] - 1) / 2, (panel.shape[0] - 1) / 2])
        first, second = strips - center
        if first @ second < -0.7 * np.linalg.norm(first) * np.linalg.norm(second):
            return "Active (2 lit)"
    if len(strips) == 0:
        return "No lit strips"
    return "Uncertain"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("images", type=Path, nargs="+", help="one centered panel per crop")
    parser.add_argument("-o", "--output", required=True, type=Path, help="output PNG")
    parser.add_argument("--screen-blue", action="store_true", help="use the blue-light profile for screen photos")
    args = parser.parse_args()

    tiles = []
    for sample in args.images:
        panel = cv2.imdecode(np.frombuffer(sample.read_bytes(), dtype=np.uint8), cv2.IMREAD_COLOR)
        if panel is None:
            parser.error(f"Cannot decode image: {sample}")
        state = classify(panel, screen_blue=args.screen_blue)
        print(f"{sample.name}: {state}")

        height, width = panel.shape[:2]
        resize = 286 / max(height, width)
        thumbnail = cv2.resize(panel, (max(1, round(width * resize)), max(1, round(height * resize))))
        h, w = thumbnail.shape[:2]
        tile = np.full((340, 320, 3), 251, dtype=np.uint8)
        top, left = (294 - h) // 2, (320 - w) // 2
        tile[top:top + h, left:left + w] = thumbnail
        cv2.putText(tile, state, (16, 321), cv2.FONT_HERSHEY_SIMPLEX, 0.68,
                    (32, 32, 32), 2, cv2.LINE_AA)
        tiles.append(tile)

    args.output.write_bytes(cv2.imencode(".png", cv2.hconcat(tiles))[1].tobytes())


if __name__ == "__main__":
    main()
