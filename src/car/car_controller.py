"""Steering for the real car, whose video arrives late.

The picture we see is about half a second old. Since then the car already moved
forward and turned, because of the last commands. The normal controller does not
know that, corrects the same error twice, and the car swings from side to side.
Here we remember the last commands, calculate where the car is now, and aim from
there. So the red dot is farther ahead on the yellow line.
"""
import time

import cv2
import numpy as np

from control.controller import Controller


def trusted(path, far=3.0, max_turn=60, gap=0.3):
    """Cut the lane where it is too far to be accurate, or where it suddenly breaks.

    Far away, a piece of the border can look like the next dash.
    """
    good, angle = [path[0]], None
    for point in path[1:]:
        step = point - good[-1]
        if np.linalg.norm(step) < gap:          # too close to know the direction
            continue
        new = np.degrees(np.arctan2(step[0], step[1]))
        turn = 0 if angle is None else abs((new - angle + 180) % 360 - 180)
        if turn > max_turn or np.linalg.norm(point) > far:
            break
        good.append(point)
        angle = new
    return np.array(good) if len(good) > 1 else path[:2]


def longer(path, length=4.0, piece=0.3, max_bend=11, trust=0.6):
    """Continue the lane after the last dash we see, with a bit less bend.

    The car may already be close to the end of the part that we see.
    """
    steps = np.diff(path, axis=0)
    angles = np.unwrap(np.arctan2(steps[:, 0], steps[:, 1]))
    sizes = np.linalg.norm(steps, axis=1)
    bend = 0.0
    if len(steps) > 1:                          # degrees for every piece
        bend = np.degrees(angles[-1] - angles[0]) / max(sizes[:-1].sum(), 0.3) * piece
    bend = np.radians(np.clip(bend * trust, -max_bend, max_bend))
    points, angle = [path[-1]], angles[-1]
    for _ in range(int(max(0, length - sizes.sum()) / piece)):
        angle += bend
        points.append(points[-1] + piece * np.array([np.sin(angle), np.cos(angle)]))
    return np.vstack([path, points[1:]]) if len(points) > 1 else path


class CarController(Controller):
    """Tuned with a run on the class track (28 Dec), with full steering (--steer 127)."""
    LOOK_AHEAD = 1.1        # from where the car is now, not from the picture
    FULL_TURN = 16
    SMOOTH = 0.7
    DELAY = 0.76            # seconds from a picture until the car reacts to it
    TURN = 36               # degrees the car turns in one floor unit with full steering
    SPEED = 1.8             # first guess: floor units the car drives in one second
    SPEEDS = 0.7, 2.8       # the slowest and the fastest speed that we believe
    CAMERA = 0.55           # focal length of the upper part of the picture / its width
    SAME_LANE = 0.5         # an old lane farther than this from the new one is wrong
    LONGEST = 5.0           # do not remember more than this
    SIDE_PULL = 0.1         # our car turns right by itself, like this much steering

    def __init__(self):
        super().__init__()
        self.clock = time.perf_counter
        self.sent = []      # (time, turn) of the last commands, -1 = full left, 1 = full right
        self.path, self.seen = None, 0.0        # the last lane and when we saw it
        self.lane = None                        # the same lane, with the part that we remember
        self.speed_now = self.SPEED             # changes with the battery, so we measure it
        self.picture = None                     # the last picture and its time
        self.sums = np.array([0.0, 0.0])

    def look(self, frame):
        """Measure the real speed: how fast the room turns when we steer."""
        now = self.clock()
        h, w = frame.shape[:2]
        gray = cv2.cvtColor(cv2.resize(frame[:int(h * 0.45)], (212, 54)), cv2.COLOR_BGR2GRAY)
        gray, last = np.float32(gray), self.picture
        self.picture = gray, now
        if last is None or not 0.01 < now - last[1] < 0.2:
            return
        (move, _), sure = cv2.phaseCorrelate(last[0], gray, cv2.createHanningWindow((212, 54), cv2.CV_32F))
        if sure > 0.1:
            self.learn(-np.degrees(move / (self.CAMERA * 212)) / (now - last[1]))

    def learn(self, rate):
        """Compare the real turn (degrees in a second) with the command that caused it."""
        old = [turn for when, turn in self.sent if when <= self.clock() - self.DELAY]
        if not old:
            return
        turn = old[-1] + self.SIDE_PULL
        self.sums = self.sums * 0.97 + [turn * rate / self.TURN, turn * turn]
        speed = (self.sums[0] + self.SPEED) / (self.sums[1] + 1)
        self.speed_now = float(np.clip(speed, *self.SPEEDS))

    def movement(self, start, stop):
        """How the car moved because of the commands between two times: place and angle."""
        ends = [when for when, _ in self.sent[1:]] + [stop]
        place, angle = np.zeros(2), 0.0
        for (when, turn), end in zip(self.sent, ends):
            seconds = min(end, stop) - max(when, start)
            if seconds > 0:
                step = np.radians(self.TURN * self.speed_now * (turn + self.SIDE_PULL) * seconds)
                middle = angle + step / 2
                place += self.speed_now * seconds * np.array([np.sin(middle), np.cos(middle)])
                angle += step
        return place, np.array([[np.cos(angle), np.sin(angle)], [-np.sin(angle), np.cos(angle)]])

    def remember(self, path, now):
        """If only a short part of the lane is visible, add the rest from the last picture."""
        if self.lane is not None:
            place, turn = self.movement(self.seen - self.DELAY, now - self.DELAY)
            old = (self.lane - place) @ turn
            gaps = np.linalg.norm(old - path[-1], axis=1)
            if gaps.min() < self.SAME_LANE:
                rest = old[gaps.argmin() + 1:]
                rest = rest[np.linalg.norm(rest - path[-1], axis=1) > 0.2]
                path = trusted(np.vstack([path, rest]), far=self.LONGEST)
        return path[np.r_[0, np.linalg.norm(np.diff(path, axis=0), axis=1).cumsum()] < self.LONGEST]

    def correct(self, angle):
        """Small errors get only a gentle turn, so the car does not swing around the line.

        Also steer a little to the left, because the car pulls to the right.
        """
        calm = angle * min(abs(angle) / self.FULL_TURN, 1)
        return calm - self.FULL_TURN * self.SIDE_PULL

    def update(self, path):
        if path is None:
            self.sent, self.path, self.lane = [], None, None
            return super().update(None)
        now = self.clock()
        if path is not self.path:               # the same path again = the lane is hidden
            self.lane = self.remember(trusted(path), now)
            self.path, self.seen = path, now
        place, turn = self.movement(self.seen - self.DELAY, now)
        lane = (longer(self.lane) - place) @ turn       # seen from where the car is now
        ahead = lane[lane[:, 1] > -0.3]
        wheel, speed = super().update(ahead if len(ahead) else lane[-1:])
        self.target = self.target @ turn.T + place      # back to the picture, for the red dot
        self.sent = self.sent[-60:] + [(now, (self.wheel - 50) / 50)]
        return wheel, speed


# which controller drives on which track (see TRACKS in car_lane.py)
CONTROLLERS = {"auto": Controller, "white": CarController}
