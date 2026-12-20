# The Amazing Race: Real-time Autonomous Control of RC Cars

**Authors:** Nerya Azani, Sharah Green  
**Course:** I2SE, Ex4 (Ariel University)  
**Version:** 0.1.0 (in development)

An end-to-end framework that drives a mini RC car **autonomously** from its FPV (first-person view) video feed. The computer does all the controlling: no human in the loop.

---

## 1. Problem Statement

Given a live video feed from an FPV RC car, design a real-time control loop that lets the car complete **as many racing laps as possible in 1 minute**, without leaving its lane.

- The track may change between runs.
- **Minimum to pass:** one full lap on the given track in under 1 minute, staying in the lane.
- **Goal:** maximize the number of laps in 1 minute.

## 2. Scope

**In scope**
- Real-time lane detection and computation of the lane center line from FPV video.
- A control loop that outputs two commands per frame: **wheel** (steering, in %) and **speed** (in %). No reverse.
- A video overlay that draws the lane center (yellow) and the current Wheel / Speed values.
- A simulation that is as close as possible to the real FPV video and car behavior, used to develop and test the controller.
- A training mechanism and benchmark, in simulation and on real videos.
- A simple smartphone-friendly web application, so students who are not CS majors can use it (KISS).
- Recording of every race: original video, overlay video, and a CSV file.

**Out of scope**
- Reverse driving.
- Any human control during a race.
- Obstacle avoidance and multi-car racing (unless added later as an extension).

## 3. Planned Approach

1. **Perception:** classical computer vision (OpenCV): crop the lower part of the frame, threshold by color/edges, find the left and right lane boundaries (the track may have no painted center line), and compute the center line as their midpoint.
2. **Control:** a steering controller (proportional / PID) on the offset between the lane center and the image center, mapped to a 0-100% wheel value. Speed is reduced in sharp turns.
3. **Same pipeline everywhere:** the identical perception and control code runs on simulation video, recorded real video, and the live car.
4. **Simulation:** to be selected after a short technical review (see To-Do step 3).

> This approach is a starting plan and may change after the technical review and first experiments.

## 4. Output Formats

Every race produces:
- the original video,
- the overlay video,
- a CSV file with the columns `time, frame, wheel, speed`, at the original video frame rate.

## 5. Planned Repository Structure

```
.
├── README.md              # problem, scope, usage
├── TODO.md                # task checklist
├── docs/
│   ├── SRS.md             # Software Requirements Specification
│   ├── sim_review.md      # technical review of simulations
│   └── results.md         # framework results and conclusions
├── src/
│   ├── perception/        # lane detection, center line
│   ├── control/           # wheel and speed controller
│   ├── overlay/           # drawing center line and controls
│   ├── sim/               # simulation interface
│   └── app/               # web app (smartphone friendly)
├── data/                  # sample videos (small files only)
├── recordings/            # race outputs (video, overlay, CSV)
├── tests/
└── requirements.txt
```

## 6. Tech Stack

- **Python 3**
- OpenCV, NumPy (vision and video)
- Flask or FastAPI (web app)
- Simulation: to be decided

## 7. Getting Started

_To be completed once the code exists._

```bash
git clone <this-repo-url>
cd <repo-folder>
pip install -r requirements.txt
```

## 8. License

MIT (see `LICENSE`).
