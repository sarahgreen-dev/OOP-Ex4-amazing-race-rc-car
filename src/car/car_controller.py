"""Steering for the real car, whose video arrives late.

The picture we see is a few tenths of a second old. The car already turned a
little since then, because of the last commands. The normal controller does not
know that, corrects the same error twice, and the car swings from side to side.
Here we remember the last commands and subtract the turn they already caused.
Everything is measured in seconds, so it also works when fewer pictures arrive.
"""
import time

from control.controller import Controller


class CarController(Controller):
    """Tuned in a simulation of our white track, with full steering (--steer 127)."""
    LOOK_AHEAD = 1.6
    FULL_TURN = 25
    SMOOTH = 1.0
    DELAY = 0.36            # seconds: how old the picture is
    TURN_RATE = 67          # degrees the car turns in one second with full steering

    def __init__(self):
        super().__init__()
        self.clock = time.perf_counter
        self.sent = []      # (time, turn) of the last commands, -1 = full left, 1 = full right

    def correct(self, angle):
        """Subtract the turn of every command that was active during the delay."""
        now = self.clock()
        ends = [when for when, _ in self.sent[1:]] + [now]
        turned = sum(turn * max(0, end - max(when, now - self.DELAY))
                     for (when, turn), end in zip(self.sent, ends))
        return angle - self.TURN_RATE * turned

    def update(self, path):
        wheel, speed = super().update(path)
        if path is None:
            self.sent = []
        else:
            self.sent = self.sent[-60:] + [(self.clock(), (self.wheel - 50) / 50)]
        return wheel, speed


# which controller drives on which track (see TRACKS in car_lane.py)
CONTROLLERS = {"auto": Controller, "white": CarController}
