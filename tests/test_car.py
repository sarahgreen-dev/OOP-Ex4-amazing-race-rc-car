"""Tests of the car commands. The packets go to this computer, not to a real car."""
import socket
import sys
import time
import unittest
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from car.car import STOP, Car, build_packet
from car.car_controller import CarController
from car.car_lane import CarLaneDetector, WhiteCarLaneDetector


class TestPacket(unittest.TestCase):
    def test_exact_bytes(self):
        self.assertEqual(build_packet(50, 0).hex(" "),
                         "ca 47 d5 00 00 00 00 00 66 80 80 80 00 00 80 99")
        self.assertEqual(build_packet(100, 70).hex(" "),
                         "ca 47 d5 00 00 00 00 00 66 c0 8a 80 00 00 ca 99")

    def test_wheel(self):
        self.assertEqual([build_packet(w, 0)[9] for w in (0, 50, 100)], [64, 128, 192])

    def test_checksum(self):
        for wheel in range(101):
            for speed in (0, 50):
                p = build_packet(wheel, speed)
                self.assertEqual(p[14], p[9] ^ p[10] ^ p[11])

    def test_limits(self):
        self.assertEqual([build_packet(w, 0)[9] for w in (-500, 500)], [64, 192])
        for speed in (-100, -1, 0):
            self.assertEqual(build_packet(50, speed)[10], 128)
        for speed in (1, 50, 100, 9999):
            self.assertEqual(build_packet(50, speed)[10], 138)

    def test_defaults_give_the_old_packets(self):
        for wheel in range(101):
            for speed, throttle in ((0, 128), (50, 138)):
                p = build_packet(wheel, speed)
                self.assertEqual((p[9], p[10]), (round(64 + wheel * 1.28), throttle))
                self.assertEqual(p, build_packet(wheel, speed, throttle=138, steer=64))

    def test_chosen_throttle_and_its_limits(self):
        for asked, sent in ((150, 150), (170, 170), (171, 170), (999, 170), (100, 128), (-5, 128)):
            self.assertEqual(build_packet(50, 50, throttle=asked)[10], sent)
            self.assertEqual(build_packet(50, 0, throttle=asked)[10], 128)

    def test_chosen_steer_and_its_limits(self):
        for asked, left, right in ((100, 28, 228), (127, 1, 255), (128, 1, 255), (999, 1, 255)):
            self.assertEqual(build_packet(0, 0, steer=asked)[9], left)
            self.assertEqual(build_packet(50, 0, steer=asked)[9], 128)
            self.assertEqual(build_packet(100, 0, steer=asked)[9], right)

    def test_boost_only_in_turns(self):
        def throttle(wheel, speed=50, base=148, boost=14):
            return build_packet(wheel, speed, base, boost=boost)[10]
        self.assertEqual([throttle(w) for w in (0, 25, 50, 75, 100)], [162, 155, 148, 155, 162])
        self.assertEqual(throttle(100, speed=0), 128)           # stop is always stop
        self.assertEqual(throttle(100, base=165, boost=50), 170)

    def test_checksum_with_chosen_values(self):
        for wheel in range(101):
            for throttle in (128, 150, 170, 999):
                for steer in (0, 64, 100, 127, 999):
                    p = build_packet(wheel, 50, throttle, steer)
                    self.assertEqual(p[14], p[9] ^ p[10] ^ p[11])


class TestCar(unittest.TestCase):
    def setUp(self):
        self.receiver = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.receiver.bind(("127.0.0.1", 0))
        self.receiver.settimeout(0.02)
        self.car = Car("127.0.0.1", self.receiver.getsockname()[1])

    def tearDown(self):
        if self.car.running:
            self.car.close()
        self.receiver.close()

    def receive(self, seconds):
        """All packets that arrive in this time, as (time, packet)."""
        packets, end = [], time.perf_counter() + seconds
        while time.perf_counter() < end:
            try:
                packets.append((time.perf_counter(), self.receiver.recv(100)))
            except socket.timeout:
                pass
        return packets

    def test_stop_before_the_first_command(self):
        self.assertEqual({p for _, p in self.receive(0.2)}, {STOP})

    def test_sends_20_times_per_second(self):
        self.assertAlmostEqual(len(self.receive(1)), 20, delta=4)

    def test_stops_after_silence(self):
        go = build_packet(70, 50)
        self.car.send(70, 50)
        start = time.perf_counter()
        packets = self.receive(0.8)
        last_go = max(t for t, p in packets if p == go) - start
        self.assertGreater(last_go, 0.2)
        self.assertLess(last_go, 0.36)
        self.assertEqual(packets[-1][1], STOP)

    def test_keeps_driving_while_commands_come(self):
        self.receive(0.1)
        for _ in range(6):
            self.car.send(70, 50)
            packets = self.receive(0.1)
        self.assertEqual(packets[-1][1], build_packet(70, 50))

    def test_car_uses_the_chosen_values(self):
        self.car.close()
        self.receive(0.1)
        self.car = Car("127.0.0.1", self.receiver.getsockname()[1], throttle=150, steer=100)
        self.car.send(100, 50)
        packet = self.receive(0.15)[-1][1]
        self.assertEqual((packet[9], packet[10]), (228, 150))

    def test_network_error_does_not_crash(self):
        class BrokenSocket:
            def sendto(self, *_):
                raise OSError("no network")

            def close(self):
                pass
        self.car.sock.close()
        self.car.sock = BrokenSocket()
        time.sleep(0.15)
        self.assertTrue(self.car.thread.is_alive())
        self.car.close()

    def test_close_sends_stop_10_times(self):
        self.car.send(70, 50)
        time.sleep(0.1)
        self.car.close()
        packets = [p for _, p in self.receive(0.1)]
        self.assertEqual(packets[-10:], [STOP] * 10)
        self.assertEqual(packets[-11], build_packet(70, 50))


class TestCarController(unittest.TestCase):
    def test_does_not_correct_twice(self):
        """The same old picture again and again: the first correction is strong, then less."""
        path = np.array([[0.4, 1.0], [0.7, 2.0]])           # the lane is on the right
        controller = CarController()
        for pictures in (25, 10):                           # per second
            controller, now = CarController(), [0.0]
            controller.clock = lambda: now[0]
            wheels = []
            for _ in range(pictures // 2 + 1):
                wheels.append(controller.update(path)[0])
                now[0] += 1 / pictures
            self.assertGreater(max(wheels), 70)
            self.assertLess(wheels[-1], max(wheels) - 5)

    def test_learns_the_real_speed(self):
        for speed in (1.0, 2.0):
            controller, now = CarController(), [0.0]
            controller.clock = lambda: now[0]
            for _ in range(100):
                controller.sent = controller.sent[-60:] + [(now[0], 1.0)]
                controller.learn(controller.TURN * speed * (1 + controller.SIDE_PULL))
                now[0] += 0.04
            self.assertAlmostEqual(controller.speed_now, speed, delta=0.1)

    def test_straight_and_lost(self):
        controller = CarController()
        wheel = controller.update(np.array([[0.0, 1.0], [0.0, 2.0]]))[0]
        self.assertTrue(44 <= wheel < 50)       # a little to the left: the car pulls right
        controller.update(np.array([[0.5, 1.0], [0.5, 2.0]]))
        controller.update(None)
        self.assertEqual(controller.sent, [])


class TestCarLane(unittest.TestCase):
    H, W = 478, 848

    def draw_track(self, paper=(155, 130, 215), det=None):
        """Pink paper (or another BGR color) with two borders and long dashes in the center."""
        det = det or CarLaneDetector()
        det.h, det.w = self.H, self.W
        img = np.full((self.H, self.W, 3), 120, np.uint8)       # gray floor
        img[int(self.H * 0.5):] = paper

        def line(x, z1, z2):
            corners = np.array([[x - 0.04, z1], [x - 0.04, z2], [x + 0.04, z2], [x + 0.04, z1]])
            cv2.fillPoly(img, [det.to_image(corners).astype(np.int32)], (20, 20, 20))

        line(-1, 0.7, 5)
        line(1, 0.7, 5)
        for z, length in ((0.8, 0.5), (1.6, 0.7), (2.6, 0.7)):
            line(0, z, z + length)
        return img

    def test_pink_track_is_found(self):
        path, source = CarLaneDetector().detect(self.draw_track())
        self.assertEqual(source, "dashes")
        self.assertEqual(len(path), 3)                          # all the dashes, also the long ones
        self.assertLess(np.abs(path[:, 0]).max(), 0.1)          # the line is in the center

    def test_white_track_is_found(self):
        white = self.draw_track((215, 215, 215), WhiteCarLaneDetector())
        path, source = WhiteCarLaneDetector().detect(white)
        self.assertEqual((source, len(path)), ("dashes", 3))
        self.assertLess(np.abs(path[:, 0]).max(), 0.1)

    def test_gray_seam_between_pages_is_not_a_line(self):
        page = np.full((self.H, self.W, 3), 215, np.uint8)
        for x in (300, 420, 540):       # pieces of a gray seam, as long as dashes
            cv2.line(page, (x, 330 + (x - 300) // 3), (x + 80, 356 + (x - 300) // 3), (110, 105, 105), 9)
        self.assertIsNone(WhiteCarLaneDetector().detect(page)[0])

    def test_white_mode_stops_on_dark_floor(self):
        floor = np.full((self.H, self.W, 3), 70, np.uint8)
        self.assertEqual(WhiteCarLaneDetector().detect(floor), (None, "lost"))

    def test_empty_gray_floor_is_lost(self):
        floor = np.full((self.H, self.W, 3), 120, np.uint8)
        path, source = CarLaneDetector().detect(floor)
        self.assertIsNone(path)
        self.assertEqual(source, "lost")


if __name__ == "__main__":
    unittest.main()
