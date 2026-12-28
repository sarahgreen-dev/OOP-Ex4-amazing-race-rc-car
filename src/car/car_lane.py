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
        return lane if lane is not None and self.paper_under(lane) >= 0.5 else None

    def paper_under(self, lane):
        """How much of the lane is on the paper and not on the floor, 0 to 1."""
        x, y = self.to_image(lane).astype(int).T
        seen = (x >= 0) & (x < self.w) & (y >= 0) & (y < self.h)
        return self.paper[y[seen], x[seen]].mean() if seen.any() else 1.0


class WhiteCarLaneDetector(CarLaneDetector):
    """Only white paper with black lines. Also works in darker light."""
    MIN_PAPER = 0.3
    # the camera, measured by comparing a run with a video of it from above
    HORIZON = 0.50
    CAM_HEIGHT = 0.42
    FOCAL = 0.50
    DARK = 0.36                 # really black, because the seams between the pages are gray
    FAR_DARK = 0.5              # far dashes are thin, so in the picture they look gray
    FAR = 2.1                   # from this distance we use FAR_DARK
    MIN_WIDTH = 0.02            # the seams are thinner than our lines
    MAX_LONG_JUMP = 1.5         # see from_dashes
    WIDTH_RANGE = 2.0           # farther than this the width is not accurate

    def on_track(self, frame):
        small = cv2.resize(frame, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_NEAREST)
        _, color, light = cv2.split(cv2.cvtColor(small, cv2.COLOR_BGR2HSV))
        white = ((light > 110) & (color < 80)).astype(np.uint8)
        white[:int(len(white) * self.ROI_TOP)] = 0
        # only the biggest white area is our paper, the others are light on the floor
        whole = cv2.morphologyEx(white, cv2.MORPH_CLOSE, np.ones((13, 13), np.uint8))
        n, labels, stats, _ = cv2.connectedComponentsWithStats(whole)
        biggest = 1 + stats[1:, cv2.CC_STAT_AREA].argmax() if n > 1 else 0
        paper = white & (labels == biggest)
        self.paper = cv2.resize(paper, (self.w, self.h), interpolation=cv2.INTER_NEAREST)
        return self.paper[int(self.h * 0.62):].mean() > self.MIN_PAPER

    def marks_mask(self, frame):
        """Near the car only really black marks count. Far away, gray ones too."""
        near, top = super().marks_mask(frame)
        self.DARK, dark = self.FAR_DARK, self.DARK
        far, _ = super().marks_mask(frame)
        self.DARK = dark
        row = int(self.to_image(np.array([[0, self.FAR]]))[0, 1]) - top
        near[:row] = far[:row]
        return near, top

    def split_marks(self, mask, top):
        """Remove the seams between the pages first, then remember where the borders are."""
        n, labels, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
        keep = np.zeros(n, np.uint8)
        for i in range(1, n):
            x, y, bw, bh, area = stats[i]
            if area >= self.MIN_AREA:
                ys, xs = np.nonzero(labels[y:y + bh, x:x + bw] == i)
                keep[i] = not self.is_seam(xs + x, ys + y + top)
        dashes, solids = super().split_marks(keep[labels], top)
        self.borders = np.zeros((self.h, self.w), np.uint8)
        for border in solids:
            x, y = self.to_image(border).round().astype(int).T
            self.borders[y.clip(0, self.h - 1), x.clip(0, self.w - 1)] = 1
        return dashes, solids

    def from_dashes(self, dashes):
        """Even a long chain is wrong if it is suddenly on the other side of the car."""
        lane = super().from_dashes(dashes)
        if lane is not None and self.distance_to_last(lane) > self.MAX_LONG_JUMP:
            return None
        return lane

    def may_be_center(self, center):
        """The floor is outside the outer border, so the lane is on its other side."""
        return self.paper_under(center) > 0.7

    def is_seam(self, x, y):
        pts = self.to_floor(x, y)
        if np.linalg.norm(pts.mean(axis=0)) > self.WIDTH_RANGE:
            return False
        # size of every pixel on the floor: far pixels cover more
        below = np.maximum(y - self.HORIZON * self.h, 1)
        area = (self.CAM_HEIGHT ** 2 * self.FOCAL * self.w / below ** 3).sum()
        return area / np.linalg.norm(np.ptp(pts, axis=0)) < self.MIN_WIDTH

    def hop(self, dashes, start, direction):
        """The lane center never crosses a border, so cut the chain there."""
        chain = super().hop(dashes, start, direction)
        for i in range(1, len(chain)):
            steps = np.linspace(chain[i - 1], chain[i], 40)
            x, y = self.to_image(steps).round().astype(int).T
            seen = (x >= 0) & (x < self.w) & (y >= 0) & (y < self.h)
            if self.borders[y[seen], x[seen]].any():
                return chain[:i]
        return chain


# "auto" finds the paper by itself (pink or white) and uses the normal controller
TRACKS = {"auto": CarLaneDetector, "white": WhiteCarLaneDetector}
