"""Mark the lane center, Wheel and Speed on an FPV video.

Usage:   python src/process_video.py input.mp4
Creates: recordings/<name>_overlay.mp4  and  recordings/<name>.csv
"""
import csv
import sys
import time
from pathlib import Path

import cv2
import numpy as np

from control.controller import Controller
from perception.real_lane import LaneDetector

YELLOW, GREEN, RED = (0, 255, 255), (0, 200, 0), (0, 0, 255)


def draw(frame, detector, controller, path, source, wheel, speed):
    out = frame.copy()
    h, w = out.shape[:2]
    if path is not None:
        line = detector.to_image(path).astype(np.int32)
        cv2.polylines(out, [line], False, YELLOW, 5, cv2.LINE_AA)
        x, y = detector.to_image(controller.target[None])[0].astype(int)
        cv2.circle(out, (int(x), int(y)), 9, RED, -1, cv2.LINE_AA)
    color = RED if source == "lost" else GREEN
    for i, text in enumerate([f"Wheel: {wheel}%", f"Speed: {speed}%"]):
        spot = (14, 36 + 34 * i)
        cv2.putText(out, text, spot, cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 0), 5, cv2.LINE_AA)
        cv2.putText(out, text, spot, cv2.FONT_HERSHEY_SIMPLEX, 1, color, 2, cv2.LINE_AA)
    if source == "lost":
        cv2.putText(out, "LANE LOST", (14, 106), cv2.FONT_HERSHEY_SIMPLEX, 1, RED, 2, cv2.LINE_AA)
    return out


def main(src):
    video = cv2.VideoCapture(src)
    if not video.isOpened():
        sys.exit(f"Cannot open video: {src}")
    fps = video.get(cv2.CAP_PROP_FPS) or 25
    size = (int(video.get(cv2.CAP_PROP_FRAME_WIDTH)), int(video.get(cv2.CAP_PROP_FRAME_HEIGHT)))
    folder = Path("recordings")
    folder.mkdir(exist_ok=True)
    name = Path(src).stem
    writer = cv2.VideoWriter(str(folder / f"{name}_overlay.mp4"),
                             cv2.VideoWriter_fourcc(*"mp4v"), fps, size)
    detector, controller = LaneDetector(), Controller()
    sources, times, frame_no = {}, [], 0
    with open(folder / f"{name}.csv", "w", newline="") as f:
        table = csv.writer(f)
        table.writerow(["time", "frame", "wheel", "speed"])
        while True:
            ok, frame = video.read()
            if not ok:
                break
            start = time.perf_counter()
            path, source = detector.detect(frame)
            wheel, speed = controller.update(path)
            times.append((time.perf_counter() - start) * 1000)
            sources[source] = sources.get(source, 0) + 1
            table.writerow([f"{frame_no / fps:.3f}", frame_no, wheel, speed])
            writer.write(draw(frame, detector, controller, path, source, wheel, speed))
            frame_no += 1
    writer.release()
    if not times:
        sys.exit("The video has no frames")
    print(f"frames: {frame_no}, video fps: {fps:.1f}")
    print(f"time per frame: average {np.mean(times):.1f} ms, slowest 5% above {np.percentile(times, 95):.1f} ms")
    print("lane found by:", ", ".join(f"{k} {100 * v / frame_no:.0f}%" for k, v in sorted(sources.items())))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
