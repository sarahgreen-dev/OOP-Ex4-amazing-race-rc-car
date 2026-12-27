# Technical Review: Simulations for the RC Car Project

**Authors:** Nerya Azani, Sharah Green  
**Status:** Complete. The simulation was chosen and works with our code.  
**Date:** December 2026

---

## 1. Purpose

The project needs an FPV (first-person view) simulation in which the same perception and control code can drive a car, so that the controller can be developed and benchmarked before and alongside real-car tests. This review compares candidate simulations against what our real setup looks like.

## 2. What the real setup looks like

From the course FPV videos and the track image:
- The track is **dark lines on a light surface**: a white or light pink surface with black marker lines, per the lecturer's latest change. The course FPV videos we tested show the white surface with black lines. The example images in the assignment PDF show an older dark mat.
- The lane has **two solid boundary lines** and a **dashed center line**; the car drives along the dashed line (see SRS section 2.5).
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

**Tested by us** (`Duckietown-small_loop-v0`, Python 3.9, Windows). Frame: `docs/img/duckietown_fpv.png`.

- **Type:** simulator in Python and OpenGL (pyglet); started as a lane-following simulator.
- **Observation:** camera image, default **480 x 640 x 3** (height x width x channels, uint8). Its README mentions 120 x 160 x 3; we measured 480 x 640 x 3. Whether it can be reduced was not tested.
- **API:** old `gym` API: `reset()` returns only the observation, `step()` returns `(obs, reward, done, info)`. (Donkey Car uses the newer gymnasium API.)
- **Actions:** two numbers in [-1, 1]: forward velocity and steering. Per its README, positive steering turns **left**, the opposite of our convention (wheel 50% = straight, above 50% = right); not verified by us.
- **Metrics:** by default `info` has no lane position. With `gym.make("Duckietown-small_loop-v0", full_transparency=True)` it adds `lane_position` (signed distance from the **right-lane** center and heading angle), speed, position and tile coordinates; `lane_position` is missing on steps where the car is outside a lane. There is **no lap count or lap time**; they would have to be computed from tile coordinates and timestamps.
- **Lane convention:** the car is expected to drive in the **right lane**, with the yellow dashed line on its left. This differs from our assumption of driving along the dashed center line.
- **Look:** dark asphalt, yellow dashed center line, white edge lines (light lines on dark, like most simulators); clean background (flat green and black), easy to crop.
- **Maps:** YAML map files and ready-made environments (`small_loop`, `straight_road`, `udem1`, ...), per its README; editing a map was not tested.

**Windows installation (three fixes, one of them fragile):**
- Environment: Python 3.9, `pyglet==1.5.27`, `trimesh<4`.
- `gym_duckietown/__init__.py` and `check_hw.py` force pyglet "headless" mode, which needs EGL (not available on Windows); changed to skip this on Windows.
- `duckietown_world/resources.py` (installed package) compared paths with `/` but received Windows `\` paths, so textures were not found; patched to normalize to `/`. **Reinstalling or upgrading this package undoes the patch.**

### 4.3 Self-built simple simulation

**Not built.** The Donkey Car simulator was enough for our needs. The idea was to use an image of our own black-on-white track, model the car as a position and heading that change according to wheel and speed, and generate the FPV view with a perspective transform in OpenCV.
- **Pros:** matches our real track, no large installation, identical control code.
- **Cons:** less realistic view and physics; more work to build and validate.

### 4.4 Not examined

CARLA and the Udacity simulator were considered at the start but not evaluated, because CARLA is a heavy installation built for real roads and we prefer smaller tools first.

## 5. Comparison

| Criterion | Donkey Car | Duckietown | Self-built |
|---|---|---|---|
| FPV view | Yes (120 x 160 x 3) | Yes (480 x 640 x 3, default) | Yes (generated) |
| Visual similarity | Low to high (best: `waveshare`) | Low to medium (dark surface, light lines; clean background) | High (our own track) |
| Steer and throttle control | Yes | Yes (velocity and steering in [-1, 1]; positive steering = left per README) | Yes (we define it) |
| Python integration | Yes (tested) | Yes, but old gym API and three fixes needed | Yes |
| Built-in metrics | Yes (cte, laps, lap time) | Lane position (with full_transparency=True); no lap metrics | We implement them |
| Windows setup effort | Medium (several steps, tested) | High (patched source and one fragile package patch) | Low |
| Custom tracks | Menu tracks; import possible (to verify) | YAML maps (per README, not tested) | Yes |
| Maintenance | Recent versions available | Not checked (needs old libraries: gym, Python 3.9, pyglet 1.5.27) | N/A |

## 6. Decision

We chose the **Donkey Car simulator with the `waveshare` track**. Reasons:
- **Light surface:** closest to our real track, unlike most other simulator tracks (light lines on dark ground).
- **Similar lane structure:** two solid boundary lines and a dashed center line, as on our real track.
- **Built-in metrics:** `info` gives the lap count, lap time and cross-track error (`cte`), which the benchmark needs directly.
- **Stable setup:** a downloaded simulator and a current Python package, with no source patches (unlike Duckietown).

**Fallbacks:**
1. **Gym-Duckietown:** works on Windows after three fixes, but it has a dark surface with light lines, no lap metrics, and one fragile package patch.
2. **Self-built simple simulation:** matches our black-on-white track, but needs more work to build and validate.

**Checks after the decision:**

| Check | Result |
|---|---|
| Can the lane be detected at 120 x 160 x 3? | **Yes.** In a 60-second run, the lane was found in every frame. The nearest white dashes are visible enough to follow; the orange lines are the backup. |
| Can our code drive the car by itself? | **Yes.** `python src/sim/drive.py` completed 6 laps in 60 seconds with 0 lane departures. More runs are reported in `test_plan.md`. |
| Can a custom black-on-white track be imported? | **Not checked.** It is not needed for now, because detection of black lines is tested on the real videos. |

**Differences from the real car to remember:**
- The `waveshare` track is an oval that we drive in one direction, so the car only turns left. Right turns are not tested in the simulation.
- The simulated car cannot turn sharply: we measured a smallest turning radius of about 0.73 m. The steering and speed values are therefore separate from those of the real car and must be tuned again on it.
- The line colors differ, so the simulation uses its own color settings (`src/sim/sim_lane.py`).

## 7. Open question

How much visual similarity is enough? The goal is to test the control loop; the perception code can still be validated separately on real videos. This should be confirmed with the teaching staff if needed.
