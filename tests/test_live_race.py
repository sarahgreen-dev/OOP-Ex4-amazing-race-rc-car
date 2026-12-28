"""Tests of the phone app with the real car, using a drawn track and a fake car."""
import tempfile
import time
import unittest
from pathlib import Path

import numpy as np

from test_lane import draw_track
from app import live_race
from app.live_race import LiveRace
from app.server import create_app
from car.car_controller import CONTROLLERS, CarController


class FakeCamera:
    """A new picture 20 times per second."""
    fps, lost = 20, False

    def __init__(self):
        self.picture = draw_track()

    def read(self):
        return self.picture, int(time.perf_counter() * 20)


class FakeCar:
    def __init__(self, throttle, steer, boost):
        self.sent, self.closed = [], False
        FakeCar.last = self

    def send(self, wheel, speed):
        self.sent.append((wheel, speed))

    def close(self):
        self.closed = True


class TestLiveRace(unittest.TestCase):
    def test_white_track_uses_its_own_steering(self):
        self.race.track = "white"
        self.web.post("/start")
        self.drive(1)
        self.assertGreater(FakeCar.last.sent[-1][1], 0)
        self.web.post("/stop")
        self.assertEqual(CONTROLLERS["white"], CarController)

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.camera = FakeCamera()
        self.race = LiveRace(folder=Path(self.tmp.name), camera=self.camera, make_car=FakeCar)
        self.web = create_app(self.race).test_client()

    def tearDown(self):
        self.race.stop()
        self.tmp.cleanup()

    def drive(self, seconds):
        """Wait like the real page, which asks for the status all the time."""
        end = time.time() + seconds
        while time.time() < end:
            self.web.get("/status")
            time.sleep(0.1)

    def test_start_drives_and_stop_stops(self):
        self.web.post("/start")
        self.drive(1)
        self.assertGreater(FakeCar.last.sent[-1][1], 0)
        answer = self.web.post("/stop").json
        self.assertEqual((answer["state"], answer["message"]), ("ready", "Stopped"))
        self.assertEqual(FakeCar.last.sent[-1], (50, 0))
        self.assertTrue(FakeCar.last.closed)
        self.assertEqual(len(list(Path(self.tmp.name).iterdir())), 3)

    def test_stops_when_the_phone_disappears(self):
        self.web.post("/start")
        self.race.thread.join(live_race.PHONE_SILENCE + 2)
        self.assertFalse(self.race.thread.is_alive())
        self.assertEqual(FakeCar.last.sent[-1], (50, 0))

    def test_stops_when_the_video_is_lost(self):
        self.web.post("/start")
        self.drive(0.5)
        self.camera.lost = True
        self.drive(0.3)
        self.assertEqual(FakeCar.last.sent[-1], (50, 0))

    def test_stops_when_the_lane_is_lost(self):
        self.camera.picture = np.full_like(self.camera.picture, 90)
        self.web.post("/start")
        self.drive(0.5)
        self.assertTrue(all(speed == 0 for _, speed in FakeCar.last.sent))


if __name__ == "__main__":
    unittest.main()
