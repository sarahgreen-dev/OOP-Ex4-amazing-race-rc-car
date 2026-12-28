"""Steering for the real car, whose video arrives late.

The picture we see is a few tenths of a second old. The car already turned a
little since then, because of the last commands. The normal controller does not
know that, corrects the same error twice, and the car swings from side to side.
Here we remember the last commands and subtract the turn they already caused.
"""

from control.controller import Controller


class CarController(Controller):
    """Tuned in a simulation of our white track, with full steering (--steer 127)."""
    LOOK_AHEAD = 1.6
    FULL_TURN = 25
    SMOOTH = 1.0
    MEMORY = 8              # how many commands are not in the picture yet
    TURN_STEP = 3.0         # degrees the car turns in one picture with full steering

    def __init__(self):
        super().__init__()
        self.sent = []      # the last commands, -1 = full left, 1 = full right

    def correct(self, angle):
        return angle - self.TURN_STEP * sum(self.sent)

    def update(self, path):
        wheel, speed = super().update(path)
        if path is None:
            self.sent = []
        else:
            self.sent = (self.sent + [(self.wheel - 50) / 50])[-self.MEMORY:]
        return wheel, speed


# which controller drives on which track (see TRACKS in car_lane.py)
CONTROLLERS = {"auto": Controller, "white": CarController}
