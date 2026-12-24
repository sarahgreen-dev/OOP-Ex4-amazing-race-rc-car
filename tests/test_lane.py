"""Automatic tests on simple drawn tracks. Run: python -m unittest discover tests"""
import sys
import unittest
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from control.controller import Controller
from perception.real_lane import LaneDetector
from sim.sim_lane import SimLaneDetector

W, H = 848, 478


def draw_track(shift=0.0, bend=0.0):
    """White paper with two borders and a dashed center line, seen by the car."""
    det = LaneDetector()
    det.h, det.w = H, W
    img = np.full((H, W, 3), 60, np.uint8)
    img[int(H * 0.53):] = 215

    def line(x0, z1, z2, width):
        z = np.linspace(z1, z2, 20)
        x = x0 + shift + bend * (z - 0.7) ** 2
        left = det.to_image(np.stack([x - width / 2, z], axis=1))
        right = det.to_image(np.stack([x + width / 2, z], axis=1))[::-1]
        cv2.fillPoly(img, [np.vstack([left, right]).astype(np.int32)], (20, 20, 20))

    for side in (-1, 1):
        line(side, 0.7, 5, 0.08)
    for z in np.arange(0.9, 4, 0.45):
        line(0, z, z + 0.22, 0.08)
    return img


def drive(img, frames=15):
    detector, controller = LaneDetector(), Controller()
    for _ in range(frames):
        path, source = detector.detect(img)
        wheel, speed = controller.update(path)
    return wheel, speed, source


class TestLane(unittest.TestCase):
    def test_simulator_picture(self):
        img = cv2.imread(str(Path(__file__).resolve().parents[1] / "docs/img/waveshare_fpv.png"))
        img = cv2.resize(img, (160, 120), interpolation=cv2.INTER_AREA)
        path, source = SimLaneDetector().detect(img)
        self.assertEqual(source, "dashes")
        self.assertLess(abs(path[0][0]), 0.3)       # the car is near the center

    def test_light_pink_track(self):
        pink = cv2.multiply(draw_track(), (0.86, 0.80, 1.0, 0))
        wheel, _, source = drive(pink)
        self.assertEqual(source, "dashes")
        self.assertAlmostEqual(wheel, 50, delta=3)

    def test_straight(self):
        wheel, speed, source = drive(draw_track())
        self.assertEqual(source, "dashes")
        self.assertAlmostEqual(wheel, 50, delta=3)

    def test_lane_on_the_right_steers_right(self):
        self.assertGreater(drive(draw_track(shift=0.4))[0], 55)

    def test_lane_on_the_left_steers_left(self):
        self.assertLess(drive(draw_track(shift=-0.4))[0], 45)

    def test_turn_is_slower_than_straight(self):
        self.assertLess(drive(draw_track(bend=0.5))[1], drive(draw_track())[1])

    def test_no_track_stops_the_car(self):
        black = np.zeros((H, W, 3), np.uint8)
        _, speed, source = drive(black)
        self.assertEqual((speed, source), (0, "lost"))

    def test_losing_the_track_while_driving_stops_the_car(self):
        detector, controller = LaneDetector(), Controller()
        for _ in range(15):
            controller.update(detector.detect(draw_track())[0])
        for _ in range(30):
            _, speed = controller.update(detector.detect(np.zeros((H, W, 3), np.uint8))[0])
        self.assertEqual(speed, 0)


if __name__ == "__main__":
    unittest.main()
