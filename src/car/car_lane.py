"""Lane detection for our car. Works on the white track and on the pink track.

The method is the same as in real_lane.py. What is different here:
- settings: the dashes are longer and the camera is tilted
- the paper is found by its color, pink or white
- only marks inside the paper count, so cracks in the floor are not dashes
- a few dashes far from the last lane are not trusted
- in a sharp turn the lane leaves the picture, so the last answer is kept longer
"""
import cv2
import numpy as np

from perception.real_lane import LaneDetector


class CarLaneDetector(LaneDetector):
    HORIZON = 0.46              # measured on a picture from our car
    CAM_HEIGHT = 0.65
    DASH_LEN = (0.05, 1.0)      # the dashes on this track are longer
    SOLID_LEN = 1.3
    MAX_HOP = 1.4
    MIN_PAPER = 0.15            # in a corner most of the picture is floor
    HOLD_FRAMES = 36            # about 1.5 seconds: keep turning through a corner
    MAX_JUMP = 0.8              # a new lane farther than this from the last one is wrong

    def on_track(self, frame):
        hue, color, light = cv2.split(cv2.cvtColor(frame, cv2.COLOR_BGR2HSV))
        pink = ((hue > 145) | (hue < 10)) & (color > 50) & (light > 90)
        white = (color < 60) & (light > 125)    # the gray floor is darker than this
        road = slice(int(self.h * 0.62), None)
        self.paper = (pink if pink[road].mean() > self.MIN_PAPER else white).astype(np.uint8)
        return self.paper[road].mean() > self.MIN_PAPER

    def marks_mask(self, frame):
        mask, top = super().marks_mask(frame)
        k = self.w // 20
        paper = cv2.copyMakeBorder(self.paper[top:], k, k, k, k, cv2.BORDER_REPLICATE)
        paper = cv2.morphologyEx(paper, cv2.MORPH_CLOSE, np.ones((k, k), np.uint8))
        paper = cv2.erode(paper, np.ones((9, 9), np.uint8))     # not the edge of the paper
        return mask & paper[k:-k, k:-k], top

    def from_dashes(self, dashes):
        lane = super().from_dashes(dashes)
        if lane is None or len(lane) >= 4:      # 4 dashes in a row are surely the lane
            return lane
        return lane if self.distance_to_last(lane) < self.MAX_JUMP else None

    def from_border(self, solids):
        lane = super().from_border(solids)
        if lane is None:
            return None
        x, y = self.to_image(lane).astype(int).T
        seen = (x >= 0) & (x < self.w) & (y >= 0) & (y < self.h)
        if seen.any() and self.paper[y[seen], x[seen]].mean() < 0.5:
            return None                         # this is the floor, not our lane
        return lane


class WhiteCarLaneDetector(CarLaneDetector):
    """Only white paper with black lines. Also works in darker light."""
    MIN_PAPER = 0.3

    def on_track(self, frame):
        _, color, light = cv2.split(cv2.cvtColor(frame, cv2.COLOR_BGR2HSV))
        self.paper = ((light > 110) & (color < 90)).astype(np.uint8)
        return self.paper[int(self.h * 0.62):].mean() > self.MIN_PAPER


# "auto" finds the paper by itself (pink or white) and uses the normal controller
TRACKS = {"auto": CarLaneDetector, "white": WhiteCarLaneDetector}
