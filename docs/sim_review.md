# Technical Review: Simulations for the RC Car Project

**Authors:** Nerya Azani, Sharah Green  
**Status:** Draft. Sections marked **TBD** have not been tested yet.  
**Date:** December 2026

---

## 1. Purpose

The project needs an FPV (first-person view) simulation in which the same perception and control code can drive a car, so that the controller can be developed and benchmarked before and alongside real-car tests. This review compares candidate simulations against what our real setup looks like.

## 2. What the real setup looks like

From the course FPV videos and the track image:
- The track is **dark lines on a light (white) surface**.
- The lane has **two solid boundary lines** and a **dashed center line**; the car drives along the dashed line (current working assumption, see SRS section 2.5).
- The camera is low and looks forward from the car (FPV).
- The controls are **wheel** and **speed** (no reverse).

## 3. Evaluation criteria

| # | Criterion | Why it matters |
|---|---|---|
| 1 | FPV camera view | Same input type as the real car |
| 2 | Visual similarity to the real track | Perception code should transfer |
| 3 | Control interface (steer, throttle) | Same outputs as the real car |
| 4 | Python integration | Our whole pipeline is in Python |
| 5 | Built-in metrics (lane error, laps, lap time) | Needed for the benchmark |
| 6 | Setup effort on Windows | KISS: students must be able to reproduce it |
| 7 | Ability to change or import tracks | To approach our black-on-white track |
| 8 | Maintenance status | Avoid abandoned tools |

## 4. Candidates

### 4.1 Donkey Car simulator (SDSandbox) with `gym-donkeycar`

**Tested by us.**

- **Versions used:** simulator `SDSandbox v25.10.06`, Python package `gym-donkeycar 1.3.1`, Python 3.11 (virtual environment created with `uv`), `gymnasium 1.4.0`.
- **Interface:** the environment is created with `gymnasium.make("donkey-<track>-v0")`. The action is `[steer, throttle]`. Each step returns the camera image (**120 x 160 x 3**, height x width x channels) and an `info` dictionary.
- **Built-in metrics in `info`:** `cte` (cross-track error, distance from the center line), `speed`, `pos`, `hit`, `lap_count`, `last_lap_time`. These match the project benchmark (laps and lane departures) directly.
- **Setup notes:**
  - The Windows simulator is a downloaded executable that must be running (and on its menu screen) before the Python script connects on port 9091.
  - Importing `gym` (old API) fails to find the environments; `import gymnasium as gym` is required.
  - Restart the simulator between runs when switching tracks.
  - Do not install the simulator inside the repository folder.

**Tracks tried:**

| Track | Camera view observed | Lines | Similarity to our track |
|---|---|---|---|
| `generated_track` | Road with trees, sky and cones | Yellow solid (left), white solid (right), no dashed center | Low |
| `circuit_launch` | Indoor hall, textured gray floor | Dashed yellow line on the left, black wall on the right | Medium: dashed line and indoor setting, but small, blurry lines and cluttered background |
| `waveshare` | Small mat in a room, low camera; the track fills the lower half of the image, shelves and walls are visible above it | Two solid orange boundary lines, white dashed center line, light gray surface | **High**: same lane structure as our track (two solid boundaries, dashed center, light background); line colors differ (orange and white instead of black) |

**Observations:**
- `waveshare`: the mat is small with sharp turns, so driving straight leaves the track within seconds (our first capture attempt ended at a wall). The white dashed line has low contrast on the light surface, while the orange boundaries stand out.
- The image is low resolution (120 x 160 x 3); distant lines become thin and blurry.
- Most tracks have **light lines on dark surfaces**, the opposite of our real track.
- The background above the horizon is cluttered (trees, walls); the perception code should ignore the upper part of the image.
- Further tracks are available in the menu (`mini_monaco`, `roboracingleague_1`, `sparkfun_avc`, `warren`, `mountain_track`) and were not tested.

### 4.2 Gym-Duckietown

**Not tested by us yet (TBD).** The points below come from the project's README (https://github.com/duckietown/gym-duckietown) and have not been verified by us.

- **Type:** a simulator written in pure Python and OpenGL (Pyglet). It started as a lane-following simulator and now also supports city driving, obstacles and other cars.
- **Observation:** a single camera image, **120 x 160 x 3** (height x width x channels, uint8), the same size as in Donkey Car.
- **Actions:** two continuous numbers between -1 and 1: forward velocity and steering. A **positive steering value turns left**, the opposite of our convention (wheel 50% = straight, above 50% = right), so a conversion is needed.
- **Maps:** YAML map files made of tiles (straight, curves, asphalt, grass, floor and others) plus objects. Ready-made environments include `Duckietown-small_loop-v0`, `straight_road`, `udem1`, `4way`, `zigzag_dists`, `loop_obstacles` and `loop_pedestrians`. Editing a map may allow a custom track.
- **Extras:** domain randomization, camera distortion and differential-drive physics.
- **Requirements (per README):** Python 3.6+, `gym`, NumPy, Pyglet, PyYAML, and PyTorch only for the included RL code. The instructions are written for older library versions, so installation on a modern setup may need an older Python in a separate environment (we plan to try Python 3.9).

**To verify by testing:** installation on Windows, what the camera view and line colors really look like, available metrics (laps, lane error), and how easy it is to edit a map.

### 4.3 Self-built simple simulation

**Not built yet (TBD).** Idea: use an image of our own black-on-white track, model the car as a position and heading that change according to wheel and speed, and generate the FPV view with a perspective transform in OpenCV.
- **Pros:** matches our real track, no large installation, identical control code.
- **Cons:** less realistic view and physics; more work to build and validate.

### 4.4 Not examined

CARLA and the Udacity simulator were considered at the start but not evaluated, because CARLA is a heavy installation built for real roads and we prefer smaller tools first.

## 5. Comparison

| Criterion | Donkey Car | Duckietown | Self-built |
|---|---|---|---|
| FPV view | Yes (120 x 160 x 3) | Yes (120 x 160 x 3, per docs) | Yes (generated) |
| Visual similarity | Low to high (best: `waveshare`) | TBD | High (our own track) |
| Steer and throttle control | Yes | Yes (velocity and steering in [-1, 1], per docs) | Yes (we define it) |
| Python integration | Yes (tested) | TBD | Yes |
| Built-in metrics | Yes (cte, laps, lap time) | TBD | We implement them |
| Windows setup effort | Medium (several steps, tested) | TBD | Low |
| Custom tracks | Menu tracks; import possible (to verify) | Yes: YAML map files (per docs, to verify) | Yes |
| Maintenance | Recent versions available | TBD | N/A |

## 6. Preliminary conclusion

**Preliminary (not final).** Donkey Car works from Python and gives the camera image plus ready-made lap and cross-track-error metrics. Its `waveshare` track has the same lane structure as our real track (two solid boundaries and a dashed center line on a light surface), which makes it the best candidate so far; the other tracks we tried differ more (light lines on dark ground). Remaining steps before deciding:
1. Test Duckietown (install and capture frames).
2. Run a first lane-detection test on `waveshare` frames (is the dashed line detectable at 120 x 160 x 3?).
3. Check whether a custom black-on-white track can be imported into Donkey Car.
4. Decide between using an existing simulation and building the simple one.

## 7. Open question

How much visual similarity is enough? The goal is to test the control loop; the perception code can still be validated separately on real videos. This should be confirmed with the teaching staff if needed.
