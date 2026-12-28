"""Read the live video of the car and keep only the newest frame."""
import threading
import time
from collections import deque

import cv2

RTSP_URL = "rtsp://172.16.11.1/live/ch00_1"
WIDTH = 848                 # the lane detector was tuned on this width
LOST_AFTER = 0.5            # seconds without a new frame = video lost


def resize(frame):
    h, w = frame.shape[:2]
    height = 2 * round(h * WIDTH / w / 2)       # video files need an even height
    return cv2.resize(frame, (WIDTH, height))


class Camera:
    def __init__(self, source=RTSP_URL):
        self.source = source
        self.fps = 20                           # our camera
        self.latest = (None, 0, 0.0)            # frame, its number, when it came
        self.running = True
        self.thread = threading.Thread(target=self.run, daemon=True)
        self.thread.start()

    def read(self):
        """Return (newest frame or None, its number)."""
        return self.latest[:2]

    @property
    def lost(self):
        return time.perf_counter() - self.latest[2] > LOST_AFTER

    def run(self):
        while self.running:                     # connect again if the video stops
            video = cv2.VideoCapture(self.source, cv2.CAP_FFMPEG,
                                     [cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, 5000,
                                      cv2.CAP_PROP_READ_TIMEOUT_MSEC, 2000])
            video.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            fps = video.get(cv2.CAP_PROP_FPS)
            if 5 <= fps <= 60:                  # live streams sometimes report nonsense
                self.fps = fps
            times = deque(maxlen=100)           # when the last pictures came
            while self.running:
                ok, frame = video.read()
                if not ok:
                    break
                self.latest = (resize(frame), self.latest[1] + 1, time.perf_counter())
                times.append(self.latest[2])
                if len(times) == 100:           # the real rate, not what the car reports
                    self.fps = max(1, round(99 / (times[-1] - times[0])))
            video.release()
            time.sleep(0.2)

    def close(self):
        self.running = False
        self.thread.join(timeout=3)
