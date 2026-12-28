# Test Plan and Benchmark

**Authors:** Nerya Azani, Sarah Green
**Status:** Complete. Measured results are in each level.

We test in four levels, from the cheapest to the most realistic. A new version moves to the next level only after it passes the previous one.

## Level 1: Automatic tests

Run `python -m unittest discover tests`. The tests draw simple tracks and check that:
- on a straight lane the wheel is about 50%,
- a lane to the right or left steers in the right direction,
- a turn is driven slower than a straight,
- when there is no track, the car stops.

**Pass:** all tests are OK.

## Level 2: Real videos

Run `python src/process_video.py <video>` on the course videos.

| Check | How | Pass |
|---|---|---|
| Lane found | Printed by the program | At least 95% of frames while the car is on the track |
| Center line is correct | Look at 20 frames spread over the video | At least 19 of 20 are on the lane center |
| Real time | "slowest 5%" printed by the program | Below 40 ms (25 frames per second) |
| CSV | Compare rows with frames | One row per frame |

First results (measured on one computer; "lane found" includes the frames where the last answer was held):

| Video | Frames | Lane found | Note |
|---|---|---|---|
| 4.mp4 | 818 | 90% | The car is picked up by hand at the end |
| 5.mp4 | 1501 | 97% | 19 of 20 checked frames are correct; one is wrong in a blurry frame at the edge of the track |
| 6.mp4 | 595 | 96% | Lost when the dashed line leaves the picture |
| 7.mp4 | 899 | 100% | Not used for tuning |
| 8.mp4 | 1455 | 100% | Not used for tuning |

Timing of 5.mp4 (two runs on the same computer): first run average 28.4 ms, slowest 5% above 44.0 ms; second run average 28.5 ms, slowest 5% above 40.7 ms. Neither run meets the 40 ms target for the slowest 5%.

## Level 3: Simulation (Donkey Car, `waveshare`)

Run 10 times for 1 minute, with no human control. Record for each run: laps, lap time, number of lane departures, and average distance from the lane center (`cte`).

**Pass:** at least one full lap in under 1 minute without leaving the lane, in 9 of 10 runs.

Results (run 1 on 26 Dec 2026, runs 2-10 on 28 Dec 2026):

| Run | Laps | Typical lap time | Lane departures | Average distance from center (% of the allowed distance) | Time per frame |
|---|---|---|---|---|---|
| 1 | 6 | 8.8 s | 0 | 9% | 21 ms |
| 2 | 6 | 8.8 s | 0 | 9% | 14 ms |
| 3 | 6 | 8.8 s | 0 | 9% | 17 ms |
| 4 | 6 | 8.8 s | 0 | 9% | 25 ms |
| 5 | 6 | 8.8 s | 0 | 9% | 15 ms |
| 6 | 6 | 8.8 s | 0 | 9% | 17 ms |
| 7 | 6 | 8.8 s | 0 | 9% | 16 ms |
| 8 | 6 | 8.8 s | 0 | 9% | 14 ms |
| 9 | 6 | 8.8 s | 0 | 9% | 14 ms |
| 10 | 6 | 8.8 s | 0 | 9% | 15 ms |

**Result: passed.** 10 of 10 runs had at least one full lap in under 1 minute without leaving the lane (at least 9 of 10 are needed).

## Level 4: Real car

1. Hold the car in the air: check that the wheels turn the right way and that it stops when the camera is covered.
2. Drive slowly, with someone ready to stop the car.
3. Timed 1-minute runs. Raise the speed only after 3 clean runs in a row.

Save for every race: original video, overlay video and CSV.

**Pass:** one full lap in under 1 minute without leaving the lane.

Results:

| Track | Date | Settings | Result | Passed |
|---|---|---|---|---|
| White | 27 Dec 2026 | `--track white --throttle 146 --steer 127` | Full lap in about 34 s, inside the lane (measured from a phone video) | Yes |
| White, class track | 28 Dec 2026, 20:23 | `--track white --throttle 146 --steer 127`, clockwise | 4 laps in 58 s (14.5, 13.8, 14.5, 14.9), the car stayed on the track, but its side was over a border line for 1 to 3.5 s in each lap (least in lap 4). Measured from a video from above | Time: yes. Lane: not fully |
| Pink | 27 Dec 2026 | `--throttle 138 --steer 64` | About 70 s without help, then left the lane in a sharp turn. Not driven again since the sharp-turn fix | Not yet |

## Tuning ("training")

The method uses classical computer vision, so there is no neural network to train. Instead we tune a few numbers in `src/control/controller.py`:

| Number | If it is too high | If it is too low |
|---|---|---|
| `LOOK_AHEAD` | Cuts corners | Zigzags |
| `FULL_TURN` | Turns too little | Turns too much |
| `MAX_SPEED` | Leaves the lane | Fewer laps |

The numbers we use now:

| Where | `LOOK_AHEAD` | `FULL_TURN` | `MAX_SPEED` / `MIN_SPEED` | File |
|---|---|---|---|---|
| Recorded videos, and the car on the pink track | 1.4 | 50 | 70 / 35 | `src/control/controller.py` |
| Simulator | 1.8 | 14 | 75 / 56 | `src/sim/drive.py` |
| Car on the white track | 1.7 | 14 | not used, see below | `src/car/car_controller.py` |

On the real car the motor power is one fixed value, `--throttle`, so `MAX_SPEED` and `MIN_SPEED` only appear on the screen.

On the white track `LOOK_AHEAD` is measured from where the car is now, and not from the late picture. The program also measures the speed of the car by itself.

Tuning steps on the class track, 28 Dec 2026. After every run we measured the recording, changed the code, and tried it first in a small simulation of the same track:

| Run | What happened | What we changed |
|---|---|---|
| 19:31 | Left the lane after about 5 s | Calculate where the car is now, because the picture is about 0.7 s late |
| 19:40 | 2 laps, over the lines in some turns, then moved back by hand | Longer delay, smoother steering, correct the pull to the right |
| 19:47 | Counterclockwise, left the lane | Remember the lane when only a short part is visible |
| 19:54 | Left the lane in the first turn | Do not trust far points and sudden breaks in the line |
| 20:05 | One lap in about 14 s, then left the lane | Gentle correction of small errors, lower motor power |
| 20:14 | Motor power 144: too slow, drove onto the inner line | Measure the speed while driving, back to 146 |
| 20:23 | **4 laps in 58 s** | |

An example of one tuning step, before and after on the same recording, is in [results.md](results.md) under "Sharp turns".

Change **one number at a time**, run the benchmark again, and keep the change only if there are more laps without more lane departures. Keep some videos out of the tuning and use them only for checking.
