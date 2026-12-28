"""Turn the lane center line into Wheel % and Speed %.

Wheel: 0 = full left, 50 = straight, 100 = full right.
Speed: 0 = stop. There is no reverse.
"""
import numpy as np


class Controller:
    LOOK_AHEAD = 1.4        # aim at the lane center this far ahead (floor units)
    FULL_TURN = 50          # target at this angle (degrees) = full steering
    MAX_SPEED, MIN_SPEED = 70, 35
    SMOOTH = 0.5            # 0 = never changes, 1 = no smoothing

    def __init__(self):
        self.wheel, self.speed = 50.0, 0.0
        self.target = None

    def look(self, frame):
        """The real car measures its speed here. See car/car_controller.py."""

    def correct(self, angle):
        """Another car can change the angle here. See car/car_controller.py."""
        return angle

    def update(self, path):
        """path: floor points of the lane center, or None if the lane is lost."""
        if path is None:                    # lane lost: slow down to a stop
            self.target = None
            self.speed *= 0.8
            return round(self.wheel), round(self.speed)
        dist = np.linalg.norm(path, axis=1)
        far = np.flatnonzero(dist >= self.LOOK_AHEAD)
        if len(far) == 0:
            self.target = path[-1]
        elif far[0] == 0:
            self.target = path[0]
        else:                               # interpolate between two points
            i = far[0]
            t = (self.LOOK_AHEAD - dist[i - 1]) / (dist[i] - dist[i - 1])
            self.target = path[i - 1] + t * (path[i] - path[i - 1])
        angle = self.correct(np.degrees(np.arctan2(self.target[0], self.target[1])))
        turn = float(np.clip(angle / self.FULL_TURN, -1, 1))
        speed = self.MAX_SPEED - (self.MAX_SPEED - self.MIN_SPEED) * abs(turn)
        self.wheel += self.SMOOTH * (50 + 50 * turn - self.wheel)
        self.speed += self.SMOOTH * (speed - self.speed)
        return round(self.wheel), round(self.speed)
