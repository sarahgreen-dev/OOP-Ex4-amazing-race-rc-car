"""Drive the Donkey Car simulator by itself, on the "waveshare" track.

1. Start the simulator and stay on its menu screen.
2. Run: python src/sim/drive.py            (60 seconds)
        python src/sim/drive.py 120        (another length)

Creates in recordings/: original video, overlay video and CSV.
"""
import csv
import logging
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import cv2
import gymnasium as gym
import gym_donkeycar  # noqa: F401  (adds the donkey tracks to gymnasium)
import numpy as np

from control.controller import Controller
from process_video import draw
from sim.sim_lane import SimLaneDetector

FPS = 20                # the simulator sends 20 pictures per second
TOP_SPEED = 1.6         # Speed 100% = this many meters per second
LANE_EDGE = 1.6         # simulator "cte" (distance from the center), a little before the border
VIEW = (640, 480)       # size of the saved videos


class SimController(Controller):
    """The simulated car turns much less than the real one, so it steers earlier."""
    LOOK_AHEAD = 1.8
    FULL_TURN = 14
    MAX_SPEED, MIN_SPEED = 75, 56


def race(env, seconds, name):
    folder = Path("recordings")
    folder.mkdir(exist_ok=True)
    code = cv2.VideoWriter_fourcc(*"mp4v")
    original = cv2.VideoWriter(str(folder / f"{name}_original.mp4"), code, FPS, VIEW)
    overlay = cv2.VideoWriter(str(folder / f"{name}_overlay.mp4"), code, FPS, VIEW)
    detector, controller = SimLaneDetector(), SimController()
    picture, info = env.reset()
    off_track, was_off, errors, work, lost = 0, False, [], [], 0
    start, far, lap_start, lap_times = np.array(info["pos"]), False, 0, []
    with open(folder / f"{name}.csv", "w", newline="") as f:
        table = csv.writer(f)
        table.writerow(["time", "frame", "wheel", "speed"])
        for n in range(int(seconds * FPS)):
            begin = time.perf_counter()
            frame = cv2.cvtColor(picture, cv2.COLOR_RGB2BGR)
            path, source = detector.detect(frame)
            wheel, speed = controller.update(path)
            lost += source == "lost"

            # save
            table.writerow([f"{n / FPS:.3f}", n, wheel, speed])
            big = cv2.resize(frame, VIEW, interpolation=cv2.INTER_NEAREST)
            original.write(big)
            detector.h, detector.w = big.shape[:2]      # draw on the big picture
            overlay.write(draw(big, detector, controller, path, source, wheel, speed))

            # wheel 0..100 -> steering -1..1; press the gas when below the wanted speed
            steer = (wheel - 50) / 50
            gas = np.clip(speed / 100 * TOP_SPEED - info["speed"], 0, 0.5) if speed else 0
            work.append((time.perf_counter() - begin) * 1000)
            picture, _, crashed, _, info = env.step(np.array([steer, gas], dtype=np.float32))

            # measure
            errors.append(abs(info["cte"]))
            is_off = errors[-1] > LANE_EDGE
            off_track += is_off and not was_off
            was_off = is_off
            # a lap = the car went far away and came back to where it started
            distance = np.linalg.norm(np.array(info["pos"]) - start)
            far = far or distance > 1.0
            if far and distance < 0.2:
                lap_times.append((n - lap_start) / FPS)
                far, lap_start = False, n
                print(f"lap {len(lap_times)}: {lap_times[-1]:.1f} seconds")
            if crashed:
                print("The car crashed or left the track:", info["hit"])
                break
    original.release()
    overlay.release()
    env.step(np.array([0, 0], dtype=np.float32))
    print(f"time: {(n + 1) / FPS:.1f} s, laps: {len(lap_times)}, left the lane: {off_track} times, "
          f"average distance from center: {np.mean(errors) / LANE_EDGE:.0%} of the allowed distance, "
          f"lane lost in {lost} frames")
    print(f"time per picture: average {np.mean(work):.0f} ms (must stay below {1000 // FPS})")


if __name__ == "__main__":
    seconds = float(sys.argv[1]) if len(sys.argv) > 1 else 60
    env = gym.make("donkey-waveshare-v0", conf={"log_level": logging.ERROR, "max_cte": 8})
    try:
        race(env, seconds, time.strftime("sim_%Y-%m-%d_%H-%M-%S"))
    finally:
        env.close()
