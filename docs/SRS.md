# Software Requirements Specification (SRS)

**Project:** The Amazing Race: Real-time Autonomous Control of RC Cars  
**Authors:** Nerya Azani, Sarah Green  
**Document version:** 1.1

---

## 1. Introduction

### 1.1 Purpose
This document specifies the requirements of a system that drives a mini RC car autonomously, in real time, using only the video from the car's FPV camera. It is intended for the project team, the teaching staff, and future students who will reuse the repository.

### 1.2 Scope
The system consists of:
- a **perception** module that finds the lane and its center line in each video frame,
- a **control** module that converts the lane center into **wheel** and **speed** commands,
- an **overlay** module that draws the lane center and the commands on the video,
- a **simulation** environment used to develop and test the controller,
- a **web application** (smartphone friendly) for running and monitoring the system,
- a **recorder** that stores the video, the overlay video, and a CSV log.

The goal is to complete as many laps as possible in 1 minute without leaving the lane. Reverse driving is not required.

### 1.3 Definitions

| Term | Meaning |
|---|---|
| FPV | First-person view: video from a camera mounted on the car |
| Lane center | The middle line between the left and right lane boundaries. On our track it is painted as a dashed line, which the system follows when it is visible |
| Wheel | Steering command in %, where 50% = straight, below 50% = left, above 50% = right |
| Speed | Forward speed command in % (no reverse) |
| Lap | One full circuit of the track |
| KISS | Keep It Simple: usable by non-CS students |

> The wheel scale follows the assignment's example (55% = slightly right of forward). The mapping to the car's hardware is in `src/car/car.py`: wheel 50% = byte 128 (straight), 0% = 128 - steer (left), 100% = 128 + steer (right), where steer is 64 by default and `--steer` can change it, up to 127. Any speed above 0 is sent as one fixed throttle value, and `--boost` can add throttle in turns.

### 1.4 References
- Assignment: Ex4, The Amazing Race (course I2SE).
- Additional FPV videos provided by the course (folder link in the assignment).

---

## 2. Overall Description

### 2.1 Product perspective
A standalone system: the camera video goes to a computer, the computer runs the control loop, and the commands go back to the car. The same lane-following method and controller are used on simulation video, recorded real video, and the live car. Only the settings differ (camera, line colors, steering and speed values).

```
FPV camera -> video stream -> [Perception] -> lane center
                                   |
                              [Control] -> wheel %, speed %
                                   |
          [Overlay + Recorder] <---+---> RC car (live mode)
```

### 2.2 Users
- **Students** (including non-CS): run the system from a smartphone or browser.
- **Teaching staff:** watch demos and review recordings.
- **Developers:** extend the perception or control code.

### 2.3 Operating environment
- Python 3 on a regular laptop or desktop computer.
- Runs offline on video files and simulation, or live with the car.
- Web interface usable from a smartphone browser on the same network.

### 2.4 Constraints
- No human in the loop during a race.
- The track may change; the solution must not be hard-coded to one track.
- Processing must keep up with the camera frame rate (real time).
- Must be demonstrable in a live demo in class.

### 2.5 Assumptions and open items
- **Track surface:** dark lines on a light surface: a white or light pink surface with black marker lines, per the lecturer's latest change. The course FPV videos we tested (4 to 8) show a white surface with black lines. A light pink surface was tested by recoloring videos, and also on recordings from our own car on the real pink track. The example images in the assignment PDF show an older dark mat, which the current code does not support.
- **Track assumption:** the car drives along the dashed center line, between two solid boundary lines. The dashed line is the main source for the lane center. A solid boundary is the backup when no dashes are found (see FR-2 to FR-4).
- **Camera:** RTSP video over the car's WiFi, 20 fps by the car's manual. Each frame is resized to 848 pixels wide. Latency: about 0.7 seconds from a picture until the car turns, measured from recordings.
- **Car commands:** UDP control packets over the car's WiFi, sent 20 times a second.
- **Simulation:** the Donkey Car simulator with the `waveshare` track (see `sim_review.md`).

---

## 3. Functional Requirements

Priority: **M** = must, **S** = should, **C** = could.

### 3.1 Perception

| ID | Requirement | Priority |
|---|---|---|
| FR-1 | The system shall accept FPV video as input from a video file, a simulation, or a live stream. | M |
| FR-2 | The system shall detect the lane markings in each frame and tell the dashed center line (short marks) from the solid boundaries (long marks). | M |
| FR-3 | The system shall compute the lane center line for each frame by connecting the center dashes, starting from the dash closest to the car. | M |
| FR-4 | The system shall handle frames where the dashes are missing: if a solid boundary is visible, estimate the center by moving it sideways by half a lane width (a fixed value), on the side that fits the previous frame; if nothing is found, keep the last valid estimate for up to 8 frames, and up to 36 frames on the real car (`src/car/car_lane.py`) so it can finish a sharp turn. After that the lane is reported as lost and the speed command drops to 0. | S |

### 3.2 Control

| ID | Requirement | Priority |
|---|---|---|
| FR-5 | The system shall output a wheel command (0-100%) for each frame, based on the lane center. | M |
| FR-6 | The system shall output a speed command (0-100%, no reverse) for each frame. | M |
| FR-7 | The system shall lower the speed in sharp turns. | S |
| FR-8 | The control loop shall run fully autonomously, with no human input. | M |

### 3.3 Overlay

| ID | Requirement | Priority |
|---|---|---|
| FR-9 | The system shall draw the lane center line in yellow on the video. | M |
| FR-10 | The system shall display the current wheel and speed values as text on the video (e.g. `Wheel: 55%  Speed: 60%`). | M |

### 3.4 Simulation

| ID | Requirement | Priority |
|---|---|---|
| FR-11 | The system shall run the same control code on a simulated FPV car. | M |
| FR-12 | The simulation shall resemble the real FPV video (camera view, track look, car behavior) as closely as practical. | M |
| FR-13 | The system shall allow a benchmark run in simulation that reports laps and lane departures. | S |

### 3.5 Recording and logging

| ID | Requirement | Priority |
|---|---|---|
| FR-14 | The system shall save the original video of each race. | M |
| FR-15 | The system shall save the overlay video of each race. | M |
| FR-16 | The system shall save a CSV file with the columns `time, frame, wheel, speed`, with one row per frame at the original video frame rate. | M |

### 3.6 Racing

| ID | Requirement | Priority |
|---|---|---|
| FR-17 | The system shall control the real car live and complete one full lap in under 1 minute without leaving the lane. | M |
| FR-18 | The system shall aim to maximize the number of laps completed in 1 minute. | S |

### 3.7 User interface

| ID | Requirement | Priority |
|---|---|---|
| FR-19 | The system shall provide a simple web application, usable from a smartphone, to start and stop a run and view the live overlay. | M |
| FR-20 | The system shall provide a clear emergency stop. | S |

---

## 4. Non-Functional Requirements

| ID | Requirement | Priority |
|---|---|---|
| NFR-1 | **Real time:** processing one frame (perception + control) shall be faster than the frame period of the camera. Latency: about 0.7 seconds from a picture until the car turns, measured from recordings. | M |
| NFR-2 | **Reliability:** the system shall not crash on a bad or missing frame. | M |
| NFR-3 | **Usability (KISS):** a student without CS background shall be able to run a demo by following the README. | M |
| NFR-4 | **Portability:** the system shall run on a standard laptop with Python 3 and `pip install -r requirements.txt`. | S |
| NFR-5 | **Adaptability:** the lane detection shall work on different tracks without code changes (parameter changes are acceptable). | S |
| NFR-6 | **Maintainability:** the code shall be split into the modules described in the README, with the same code used in simulation and on the car. | S |

---

## 5. External Interfaces

- **Video input:** video file, simulation frames, or the car's camera (RTSP over the car's WiFi, frames resized to 848 pixels wide).
- **Car command output:** wheel % and speed % sent to the RC car in UDP control packets, 20 times a second.
- **Web app:** HTTP interface in a browser.
- **Files out:** original video, overlay video, and CSV (see FR-14 to FR-16).

---

## 6. Verification and Acceptance

| Requirement | How it is verified |
|---|---|
| FR-2, FR-3, FR-9, FR-10 | Run on the course FPV videos and inspect the overlay visually. |
| FR-5, FR-6, FR-8 | Run in simulation with no manual input; check the CSV log. |
| FR-11, FR-12, FR-13 | Run the simulation benchmark; compare the simulation view with real video. |
| FR-14 to FR-16 | Check that the three output files exist after each race and the CSV row count matches the frame count. |
| FR-17, FR-18 | Timed live runs on the real track; count laps and lane departures. |
| NFR-1 | Measure per-frame processing time. |
| NFR-3 | A person who did not write the code follows the README and runs the demo. |

**Acceptance criteria for the project:**
1. The overlay works on the provided real FPV video.
2. The controller drives the simulation without leaving the lane.
3. The real car completes at least one lap in under 1 minute without leaving the lane, with no human control.
4. Recordings (original, overlay, CSV) exist for each race.

---

## 7. Revision History

| Version | Date | Description |
|---|---|---|
| 0.1 | Dec 2026 | First draft |
| 0.2 | 27 Dec 2026 | Simulation chosen; lane center requirements (FR-2 to FR-4) updated to match the code, which follows the dashed center line first |
| 1.0 | 28 Dec 2026 | Camera, car commands and steering range updated to match the real car |
| 1.1 | 28 Dec 2026 | Latency measured, steering uses the measured speed of the car |
