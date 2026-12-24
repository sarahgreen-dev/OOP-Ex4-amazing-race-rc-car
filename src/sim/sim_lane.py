"""Lane detection for the simulator track (Donkey Car, "waveshare").

Everything is the same as on the real track, except the camera and the colors:
the borders are orange and the dashes are white on light gray.
"""
import cv2
import numpy as np

from perception.real_lane import LaneDetector

ORANGE_LO, ORANGE_HI = (8, 110, 110), (28, 255, 255)
BRIGHTER = 12           # a dash is this much brighter than the mat around it


class SimLaneDetector(LaneDetector):
    HORIZON = 0.376
    CAM_HEIGHT = 0.96
    FOCAL = 0.45
    ROI_TOP = 0.44
    MIN_AREA = 4
    DASH_LEN = (0.05, 0.9)
    DASH_WID = 0.35
    MAX_HOP = 1.6

    def on_track(self, frame):
        return True             # the mat is gray, so there is no "white paper" check

    def marks_mask(self, frame):
        top = int(self.h * self.ROI_TOP)
        part = frame[top:]
        hsv = cv2.cvtColor(part, cv2.COLOR_BGR2HSV)
        borders = cv2.inRange(hsv, ORANGE_LO, ORANGE_HI) > 0
        gray = cv2.cvtColor(part, cv2.COLOR_BGR2GRAY)
        k = max(3, self.w // 10) | 1
        around = cv2.medianBlur(gray, k)
        dashes = (gray.astype(int) > around.astype(int) + BRIGHTER) & (hsv[..., 1] < 60) & (gray > 150)
        # the edge of the mat is noisy, so ignore dashes next to the dark floor
        floor = ((gray < 110) | (hsv[..., 1] > 90)) & ~borders
        floor = cv2.morphologyEx(floor.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        dashes &= cv2.dilate(floor, np.ones((7, 7), np.uint8)) == 0
        return (borders | dashes).astype(np.uint8), top
