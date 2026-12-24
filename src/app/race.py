"""One race: read frames, find the lane, decide wheel and speed, record it all."""
import csv
import threading
import time
from pathlib import Path

import cv2

from control.controller import Controller
from perception.real_lane import LaneDetector
from process_video import draw

RACE_SECONDS = 60


def send_to_car(wheel, speed):
    """The real car is not connected yet. Its commands will be sent from here."""


class Race:
    def __init__(self, source, folder="recordings"):
        self.source, self.folder = source, Path(folder)
        self.lock = threading.Lock()
        self.thread = None
        self.stop_now = threading.Event()
        self.jpeg = None                # the last marked picture
        self.info = {"state": "ready", "wheel": 50, "speed": 0, "time": 0.0,
                     "lane": True, "message": "", "saved": ""}

    def start(self):
        with self.lock:
            if self.thread and self.thread.is_alive():
                return                  # already racing
            self.stop_now.clear()
            self.info.update(state="racing", wheel=50, speed=0, time=0.0,
                             lane=True, message="", saved="")
            self.thread = threading.Thread(target=self.run, daemon=True)
            self.thread.start()

    def stop(self):
        self.stop_now.set()
        send_to_car(50, 0)
        if self.thread:
            self.thread.join(timeout=3)

    def run(self):
        message = "Finished"
        try:
            message = self.drive()
        except Exception as error:      # never leave the car driving after a crash
            message = f"Error: {error}"
        finally:
            send_to_car(50, 0)
            self.info.update(state="ready", wheel=50, speed=0, message=message)

    def drive(self):
        video = cv2.VideoCapture(self.source)
        if not video.isOpened():
            return "Cannot open the video"
        fps = video.get(cv2.CAP_PROP_FPS) or 25
        size = (int(video.get(cv2.CAP_PROP_FRAME_WIDTH)), int(video.get(cv2.CAP_PROP_FRAME_HEIGHT)))
        self.folder.mkdir(exist_ok=True)
        name = time.strftime("race_%Y-%m-%d_%H-%M-%S")
        code = cv2.VideoWriter_fourcc(*"mp4v")
        original = cv2.VideoWriter(str(self.folder / f"{name}_original.mp4"), code, fps, size)
        overlay = cv2.VideoWriter(str(self.folder / f"{name}_overlay.mp4"), code, fps, size)
        detector, controller = LaneDetector(), Controller()
        message = "Finished"
        begin = time.perf_counter()
        try:
            with open(self.folder / f"{name}.csv", "w", newline="") as f:
                table = csv.writer(f)
                table.writerow(["time", "frame", "wheel", "speed"])
                n = 0
                while n / fps < RACE_SECONDS:
                    if self.stop_now.is_set():
                        message = "Stopped"
                        break
                    ok, frame = video.read()
                    if not ok:
                        break
                    path, source = detector.detect(frame)
                    wheel, speed = controller.update(path)
                    send_to_car(wheel, speed)
                    marked = draw(frame, detector, controller, path, source, wheel, speed)
                    table.writerow([f"{n / fps:.3f}", n, wheel, speed])
                    original.write(frame)
                    overlay.write(marked)
                    self.jpeg = cv2.imencode(".jpg", marked, [cv2.IMWRITE_JPEG_QUALITY, 75])[1].tobytes()
                    n += 1
                    self.info.update(wheel=wheel, speed=speed, time=n / fps, lane=source != "lost")
                    # play the video at its real speed
                    self.stop_now.wait(max(0, begin + n / fps - time.perf_counter()))
        finally:
            video.release()
            original.release()
            overlay.release()
        self.info["saved"] = name
        return message
