"""Drive the real car by its camera. Connect to the car's WiFi first.

python src/car/drive_car.py         steering only, the car does not move
python src/car/drive_car.py --go    the car really drives
python src/car/drive_car.py --video recordings/x_original.mp4
                                    check the lane detection on a saved video, no car
Add --track white for black lines on white paper. The default is the pink track.

Q, ESC, SPACE or closing the window = stop and exit.
(Q needs an English keyboard. ESC and SPACE always work.)
Driving creates in recordings/: original video, overlay video and CSV.
"""
import argparse
import csv
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import cv2
import numpy as np

from car.camera import Camera, resize
from car.car import STEER, THROTTLE_GO, Car
from car.car_controller import CarController
from car.car_lane import TRACKS
from control.controller import Controller
from process_video import draw

WINDOW = "RC car"
CONTROLLERS = {"pink": Controller, "white": CarController}
EXIT_KEYS = (ord("q"), ord("Q"), 27, ord(" "))      # 27 = ESC
CONNECT_TIME = 5            # seconds the first connection may take before we warn


def show(picture, text=""):
    picture = picture.copy()
    cv2.putText(picture, text, (14, picture.shape[0] - 20),
                cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2, cv2.LINE_AA)
    cv2.imshow(WINDOW, picture)


def want_exit():
    key = cv2.waitKey(1) & 0xFF
    return key in EXIT_KEYS or cv2.getWindowProperty(WINDOW, cv2.WND_PROP_VISIBLE) < 1


def open_video(path, fps, frame):
    size = (frame.shape[1], frame.shape[0])
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), fps, size)
    if not writer.isOpened():
        raise OSError(f"Cannot create {path}")
    return writer


def drive(camera, car, go, table, base, videos, track="pink"):
    detector, controller = TRACKS[track](), CONTROLLERS[track]()
    picture = np.zeros((478, 848, 3), np.uint8)     # black until the first frame
    mode = "" if go else "STEERING ONLY"
    last, n, begin = 0, 0, time.perf_counter()
    warned = False
    show(picture, "WAITING FOR VIDEO")
    while not want_exit():
        frame, number = camera.read()
        if camera.lost:
            car.send(50, 0)
            detector, controller = TRACKS[track](), CONTROLLERS[track]()     # forget the old lane
            show(picture, "VIDEO LOST")
            connecting = last == 0 and time.perf_counter() - begin < CONNECT_TIME
            if not warned and not connecting:
                print("No video: check the car battery and that the PC is on the car's WiFi", flush=True)
                warned = True                       # once per loss
            continue
        warned = False
        if number == last:
            continue                                # no new frame yet
        last = number

        path, source = detector.detect(frame)
        wheel, speed = controller.update(path)
        if source == "lost" or not go:
            speed = 0                               # stop now, do not slow down slowly
        car.send(wheel, speed)

        picture = draw(frame, detector, controller, path, source, wheel, speed)
        show(picture, mode)
        if not videos:
            videos += [open_video(f"{base}_{kind}.mp4", camera.fps, frame)
                       for kind in ("original", "overlay")]
        videos[0].write(frame)
        videos[1].write(picture)
        table.writerow([f"{time.perf_counter() - begin:.3f}", n, wheel, speed])
        n += 1


def check_video(name, track="pink"):
    """Run the lane detection on a saved video. No car and no WiFi."""
    video = cv2.VideoCapture(name)
    if not video.isOpened():
        sys.exit(f"Cannot open video: {name}")
    detector = TRACKS[track]()
    counts = dict.fromkeys(("dashes", "border", "hold", "lost"), 0)
    while True:
        ok, frame = video.read()
        if not ok:
            break
        counts[detector.detect(resize(frame))[1]] += 1
    video.release()
    frames = sum(counts.values())
    if not frames:
        sys.exit("The video has no frames")
    print(f"frames: {frames}")
    for source, count in counts.items():
        print(f"{source}: {100 * count / frames:.1f}%")


def main(go, throttle=THROTTLE_GO, steer=STEER, track="pink", boost=0):
    folder = Path("recordings")
    folder.mkdir(exist_ok=True)
    base = folder / time.strftime("car_%Y-%m-%d_%H-%M-%S")
    videos = []
    car = Car(throttle=throttle, steer=steer, boost=boost)
    try:
        cv2.namedWindow(WINDOW)
        camera = Camera()
        with open(f"{base}.csv", "w", newline="") as f:
            table = csv.writer(f)
            table.writerow(["time", "frame", "wheel", "speed"])
            drive(camera, car, go, table, base, videos, track)
        car.close()                                 # stop the car before anything slow
        camera.close()
    finally:                                        # also after an error or Ctrl+C
        if car.running:
            car.close()
        for video in videos:
            video.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    choice = parser.add_mutually_exclusive_group()
    choice.add_argument("--go", action="store_true", help="let the car really drive")
    choice.add_argument("--video", metavar="FILE", help="only check the detection on a saved video")
    parser.add_argument("--throttle", type=int, default=THROTTLE_GO,
                        help="driving throttle, 128 = stop, at most 170 (default %(default)s)")
    parser.add_argument("--steer", type=int, default=STEER,
                        help="how far the wheels turn, at most 127 (default %(default)s)")
    parser.add_argument("--boost", type=int, default=0,
                        help="extra throttle in a full turn (default %(default)s)")
    parser.add_argument("--track", choices=TRACKS, default="pink",
                        help="color of the paper (default %(default)s)")
    args = parser.parse_args()
    if args.video:
        check_video(args.video, args.track)
    else:
        main(args.go, args.throttle, args.steer, args.track, args.boost)
