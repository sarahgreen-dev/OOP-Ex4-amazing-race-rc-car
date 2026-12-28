# The Amazing Race: Real-time Autonomous Control of RC Cars

**Authors:** Nerya Azani, Sarah Green  
**Course:** I2SE, Ex4 (Ariel University)  
**Version:** 1.1.0

An end-to-end framework that drives a mini RC car **autonomously** from its FPV (first-person view) video feed. The computer does all the controlling: no human in the loop.

## Our final run: 4 laps in 1 minute

**This is the run that we submit.** White class track, 28 December 2026, 20:23. The car drove the whole minute by itself.

<img src="docs/img/full_lap.gif" alt="The car drives four laps by itself on the class track" width="260">

| Lap | 1 | 2 | 3 | 4 | Together |
|---|---|---|---|---|---|
| Time | 14.5 s | 13.8 s | 14.5 s | 14.9 s | **58 s** |

**[Watch the final run](https://drive.google.com/file/d/1CGRlE9igjKmcwbKDQloP0N-xHjntpbYl/view?usp=sharing)**: the view from above next to the car's camera, with a clock and a lap counter.

| File of this run | Link |
|---|---|
| Original video | [open](https://drive.google.com/file/d/15HJnSOVMZZZWwGBV8vYwps9W5mi13ZUe/view?usp=sharing) |
| Overlay video (lane center, wheel, speed) | [open](https://drive.google.com/file/d/1SaLMn5OrHhETommf_E1X5xSb6-R0HQq7/view?usp=sharing) |
| CSV (time, frame, wheel, speed) | [open](https://drive.google.com/file/d/17iIIA8mxtbFbtiki1wQLBIlxJEynUe5P/view?usp=sharing) |

The code on the `main` branch is the code of this run. The car stayed on the track, but in every lap its side went over a border line for a short time. The exact numbers are in [results.md](docs/results.md). In the videos the room is blurred for privacy. The animation is about 6 times faster than real life.

## Where to find each part of the assignment

| Part | Where |
|---|---|
| 1. Problem and scope | Sections 1 and 2 below |
| 2. SRS | [docs/SRS.md](docs/SRS.md) |
| 3. Review of simulations | [docs/sim_review.md](docs/sim_review.md) |
| 4. Simulation | Donkey Car, `waveshare` track. Section 7 below explains how to run it |
| 5. Control loop in the simulation | `src/sim/drive.py`: 6 laps in 1 minute, in 10 of 10 runs |
| 6. Overlay on a real video | `src/process_video.py`: lane center, wheel and speed |
| 7. Training and benchmark | [docs/test_plan.md](docs/test_plan.md), "Tuning" and levels 2 to 4 |
| 8. Testing strategy | [docs/test_plan.md](docs/test_plan.md), and 39 automatic tests in `tests/` |
| 9. Recorded races | [Google Drive](https://drive.google.com/drive/folders/1REVPQRWoR-CYgF4yl0znn4Ak_pCNh8rW?usp=sharing): the final run, one more run (`smoother version`) and a simulator run |
| 10. Recorded run on the class track | The final run above |
| 11. Description of the results | [docs/results.md](docs/results.md) |
| Web app for the phone | Quick Start below, `src/app/` |

---

## Quick Start: drive the car

Works on **Windows** and on a **Mac**. Do steps 1 to 3 with your normal internet.

1. Install [Python 3](https://www.python.org/downloads/) and [Git](https://git-scm.com/downloads). On Windows, tick "Add python.exe to PATH" when you install Python.
2. Open PowerShell (Windows) or Terminal (Mac) and run:

```bash
git clone https://github.com/sarahgreen-dev/OOP-Ex4-amazing-race-rc-car.git
cd OOP-Ex4-amazing-race-rc-car
```

3. Start the app. The first time, it installs what it needs and takes a few minutes.

| Computer | How to start |
|---|---|
| Windows | Double-click `start_app.bat` in the project folder, or run `.\start_app.bat` |
| Mac | Run `bash start_app.command` |

4. Turn on the car and wait for the blinking green light. Connect the computer to the car's WiFi. The password is the last 8 digits of the network name. Only one device can be connected to the car, so disconnect any phone from it.
5. Go back to the window of the app, press Enter, and choose 1 for the white track or 2 for the pink track (no full lap on the pink track yet).
6. The app opens in the browser. If it does not, open **http://localhost:8000** on the same computer. The link works only while the app is running.
7. **First time: hold the car in the air.** Press START and check that the wheels turn, then press STOP and check that they stop.
8. Put the car in the middle of the lane, on a long straight part, facing clockwise, and press START. Do not hold the car after START. It drives by itself for 1 minute. STOP stops it at any time.
9. To finish, press STOP and only then close the window.

Next time, start from step 3.

**Use it from your phone:** connect the phone to the computer with a USB cable and turn on USB tethering (on an iPhone: Personal Hotspot). Then open on the phone one of the addresses that the window of the app shows. If one does not open, try the next.

**What you see in the app:**

<img src="docs/img/phone_app.png" alt="The app on a phone during a run" width="240">

| On the screen | Meaning |
|---|---|
| Yellow line | The lane center that the computer found |
| Red dot | The point the car is driving to |
| Wheel | 50% = straight, below 50% = left, above 50% = right |
| Speed | The speed the program asks for, 0% = stop |
| START / STOP | Start a 1-minute race / stop the car now |

After every race, the original video, the video with the marks and a CSV file are saved in the `recordings` folder.

**If something goes wrong:**

| Problem | What to do |
|---|---|
| "Cannot see the car's camera" | Check that the computer is still on the car's WiFi, then turn the car off and on and connect again |
| "No module named ..." or the installation stopped | Go back to normal internet, delete the `.venv` folder and start the app again |
| "Lane lost" and the car does not move | Put the car on the track, so that the camera sees the dashed line |
| The computer asks to allow network access | Allow it (Windows firewall, or "local network" on a Mac) |
| The app does not open on the phone | Use the app on the computer, it is the same page |

No car? See section 7 for running on a recorded video or in the simulator.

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

## 3. Approach

1. **Perception (real track, black lines on white or pink):** find the black marks on the paper and convert them to positions on the floor. Short marks are the dashed center line, long marks are the solid borders. Starting from the dash closest to the car, hop from dash to dash: this chain is the lane center. If no dashes are visible, use a solid border moved half a lane width sideways. `src/car/car_lane.py` holds the settings for our car, on the white and pink tracks.
2. **Control:** aim at a point on the lane center a short distance ahead. The angle to that point sets the wheel (0-100%, 50 = straight). The requested speed is lower in turns, and it is zero when the lane is lost. On the real car every speed above zero is sent as one fixed motor power.
3. **Same control code everywhere:** the goal is to use one controller for recorded video, the simulation and the live car.
4. **Simulation:** Donkey Car simulator with the `waveshare` track (see `docs/sim_review.md`).

## 4. Output Formats

Every race produces:
- the original video,
- the overlay video,
- a CSV file with the columns `time, frame, wheel, speed`, at the original video frame rate.

Example recordings (original, overlay and CSV): [Google Drive folder](https://drive.google.com/drive/folders/1REVPQRWoR-CYgF4yl0znn4Ak_pCNh8rW?usp=sharing)

## 5. Repository Structure

```
.
├── README.md
├── docs/
│   ├── SRS.md                 # Software Requirements Specification
│   ├── results.md             # results and what we learned
│   ├── sim_review.md          # technical review of simulations
│   └── test_plan.md           # testing strategy and benchmark
├── src/
│   ├── process_video.py       # marks a video and writes the CSV
│   ├── perception/
│   │   ├── real_lane.py       # lane center on the real track
│   │   └── lane_overlay.py    # first test on one simulator image
│   ├── control/
│   │   └── controller.py      # wheel and speed
│   ├── sim/
│   │   ├── drive.py           # drives the simulator by itself
│   │   └── sim_lane.py        # lane center on the simulator track
│   ├── car/                   # the real car
│   │   ├── drive_car.py       # start here
│   │   ├── camera.py          # live video from the car
│   │   ├── car_lane.py        # lane center on the white and pink tracks
│   │   ├── car_controller.py  # steering for the late video
│   │   └── car.py             # sends wheel and speed to the car
│   └── app/                   # smartphone web app
│       ├── server.py          # start here
│       ├── race.py            # one race: drive and record
│       ├── live_race.py       # a race with the real car
│       └── index.html         # the page
├── tests/
│   ├── test_lane.py           # tests of lane detection and control
│   ├── test_car.py            # tests of the car commands and the pink track
│   ├── test_app.py            # tests of the web app
│   └── test_live_race.py      # tests of the web app with the real car
├── recordings/                # outputs (created when you run the code)
├── start_app.bat              # Windows: starts the phone app for the real car
├── start_app.command          # Mac: the same
├── requirements.txt
└── requirements-sim.txt       # extra package for the simulator
```

## 6. Tech Stack

- **Python 3**
- OpenCV, NumPy (vision and video)
- Flask (web app)
- Simulation: Donkey Car simulator (`waveshare` track)

## 7. Getting Started

You need Python 3.

```bash
git clone https://github.com/sarahgreen-dev/OOP-Ex4-amazing-race-rc-car.git
cd OOP-Ex4-amazing-race-rc-car
python -m pip install -r requirements.txt
```

**Mark a video** (download an FPV video of the white track from the course folder first):

```bash
python src/process_video.py path/to/video.mp4
```

This creates `recordings/<name>_overlay.mp4` and `recordings/<name>.csv`.
In the video, the yellow line is the lane center and the red dot is the point the car aims at.

**Run the phone app on a recorded video** (for the real car, see "Drive the real car from the phone" below):

```bash
python src/app/server.py path/to/video.mp4
```

Open the printed address on a phone in the same Wi-Fi and press START. Press STOP to end the run at any time. Every run saves the original video, the overlay video and the CSV in `recordings/`.

**Drive in the simulator** (Donkey Car, `waveshare` track):

1. Download the simulator from the [gym-donkeycar releases page](https://github.com/tawnkramer/gym-donkeycar/releases) and start it. Stay on its menu screen.
2. Install its Python package (Git is needed): `python -m pip install -r requirements-sim.txt`
3. Run `python src/sim/drive.py` for a 1-minute race with no human control.

It prints the laps and the lane departures, and saves both videos and the CSV in `recordings/`.

**Drive the real car:**

1. Turn on the car and connect the computer to its WiFi (see Quick Start).
2. Run `python src/car/drive_car.py`. This is steering only: the wheels turn, but the car does not drive. Check that the video appears and the yellow line is on the lane center.
3. Lift the wheels off the ground the first time, and run `python src/car/drive_car.py --go`. Now the car drives by itself.

On the white track, this command completed 4 laps in one minute. Charge the car first and drive clockwise, because our car turns left less sharply:

```bash
python src/car/drive_car.py --track white --go --throttle 146 --steer 127
```

Press ESC or SPACE in the video window to stop the car and exit. Every run saves both videos and the CSV in `recordings/`.

**Drive the real car from the phone:** connect the computer to the car's WiFi (see Quick Start), connect the phone to the computer with a USB cable and turn on USB tethering (on an iPhone: Personal Hotspot). Then run the command below and try the printed addresses on the phone until one opens:

```bash
python src/app/server.py --car --track white --throttle 146 --steer 127
```

`start_app.bat` (Windows) and `start_app.command` (Mac) do the same without typing the command.

Press STOP on the phone to stop the car.

| Option | Meaning | Default | Limit |
|---|---|---|---|
| `--throttle` | driving power, 128 = stop. In turns, `--boost` is added to it | 138 | 170 |
| `--steer` | how far the wheels turn | 64 | 127 |
| `--boost` | extra power in turns | 0 | |
| `--track` | `auto` finds white or pink paper. `white` also uses the steering in `car_controller.py`, which corrects for the late video and measures the speed of the car | auto | |

**Run the tests:**

```bash
python -m unittest discover tests
```

### Status

| Part | Status |
|---|---|
| Lane center, wheel and speed on real video | Working (white track) |
| Driving in the simulation | Working |
| Web app | Working: starts and stops the real car from the phone (white track), and also runs on a recorded video |
| Live car | Working: 4 laps by itself in one minute on the white class track, no full lap on the pink track yet |

## 8. License

MIT (see `LICENSE`).
