"""A race with the real car, started and stopped from the phone.

The same page and buttons as with a recorded video. Here the pictures come from
the car's camera and the commands go to the car.
"""
import csv
import queue
import threading
import time

import cv2

from app.race import RACE_SECONDS, Race
from car.camera import Camera
from car.car import STEER, THROTTLE_GO, Car
from car.car_controller import CONTROLLERS
from car.car_lane import TRACKS
from process_video import draw

PHONE_SILENCE = 2.0         # seconds without the phone = stop the car
CONNECT_TIME = 10           # seconds to wait for the first picture


class Recorder:
    """Save the videos in the background, so that the driving does not wait for the disk."""

    def __init__(self, names, fps, size):
        code = cv2.VideoWriter_fourcc(*"mp4v")
        self.videos = [cv2.VideoWriter(name, code, fps, size) for name in names]
        self.waiting = queue.Queue(maxsize=60)
        self.thread = threading.Thread(target=self.run)
        self.thread.start()

    def add(self, *frames):
        self.waiting.put(frames)

    def run(self):
        while (frames := self.waiting.get()) is not None:
            for video, frame in zip(self.videos, frames):
                video.write(frame)

    def close(self):
        self.waiting.put(None)
        self.thread.join()
        for video in self.videos:
            video.release()


class LiveRace(Race):
    def __init__(self, throttle=THROTTLE_GO, steer=STEER, folder="recordings",
                 camera=None, make_car=Car, track="auto", boost=0):
        super().__init__(None, folder)
        self.throttle, self.steer, self.boost, self.track = throttle, steer, boost, track
        self.camera = camera or Camera()
        self.make_car = make_car
        self.phone_seen = 0.0               # the server updates this on every request

    def drive(self):
        car = self.make_car(throttle=self.throttle, steer=self.steer, boost=self.boost)
        try:
            return self.race_loop(car)
        finally:                            # also after an error
            car.close()

    def race_loop(self, car):
        self.folder.mkdir(exist_ok=True)
        name = time.strftime("race_%Y-%m-%d_%H-%M-%S")
        detector, controller = TRACKS[self.track](), CONTROLLERS[self.track]()
        recorder, n, last = None, 0, self.camera.read()[1]
        opened, begin = time.perf_counter(), None
        try:
            with open(self.folder / f"{name}.csv", "w", newline="") as f:
                table = csv.writer(f)
                table.writerow(["time", "frame", "wheel", "speed"])
                while True:
                    now = time.perf_counter()
                    if self.stop_now.is_set():
                        return "Stopped"
                    if now - self.phone_seen > PHONE_SILENCE:
                        return "Stopped: no connection to the phone"
                    if begin is not None and now - begin >= RACE_SECONDS:
                        return "Finished"
                    if self.camera.lost:
                        car.send(50, 0)
                        self.info.update(speed=0, lane=False)
                        detector, controller = TRACKS[self.track](), CONTROLLERS[self.track]()
                        if begin is None and now - opened > CONNECT_TIME:
                            return "Cannot see the car's camera. Check the battery and the car's WiFi"
                        time.sleep(0.02)
                        continue
                    frame, number = self.camera.read()
                    if number == last:              # no new picture yet
                        time.sleep(0.002)
                        continue
                    last = number
                    begin = now if begin is None else begin

                    path, source = detector.detect(frame)
                    controller.look(frame)
                    wheel, speed = controller.update(path)
                    if source == "lost":
                        speed = 0
                    if not self.stop_now.is_set():
                        car.send(wheel, speed)
                    marked = draw(frame, detector, controller, path, source, wheel, speed)
                    if recorder is None:
                        names = [str(self.folder / f"{name}_{kind}.mp4") for kind in ("original", "overlay")]
                        recorder = Recorder(names, self.camera.fps, (frame.shape[1], frame.shape[0]))
                        self.info["saved"] = name
                    recorder.add(frame, marked)
                    table.writerow([f"{now - begin:.3f}", n, wheel, speed])
                    self.jpeg = cv2.imencode(".jpg", marked, [cv2.IMWRITE_JPEG_QUALITY, 75])[1].tobytes()
                    n += 1
                    self.info.update(wheel=wheel, speed=speed, time=now - begin, lane=source != "lost")
        finally:
            car.send(50, 0)                 # stop first, then close the files
            if recorder:
                recorder.close()
                seconds = time.perf_counter() - begin
                print(f"{n / seconds:.0f} pictures per second (good: 18 or more)")
