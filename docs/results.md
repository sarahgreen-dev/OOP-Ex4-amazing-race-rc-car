# Results

**Authors:** Nerya Azani, Sarah Green

Our car drives by itself. On the white class track it completed 4 laps in one minute, about 14.5 seconds for a lap. In the simulator it completes 6 laps per minute. On the pink track it has not completed a lap yet.

## What we built

The computer receives live video from the car and sends back two commands: wheel and speed. For every picture the program does three things:

1. It finds the dashed line in the middle of the lane. If the dashes are not visible, it uses the solid border line instead.
2. It picks a point on that line, a short distance ahead of the car.
3. It steers toward that point. The harder it needs to turn, the lower the speed it asks for.

The same control method runs on recorded videos, in the simulator and on the real car. On the real car the motor power is one fixed value, with an option to add power in turns. A simple web page on the phone starts and stops a race and shows the live picture.

## Results

| Test | Result | Target | Passed |
|---|---|---|---|
| Simulator, 10 runs of 1 minute | 6 laps in every run, 0 lane departures | 1 lap, in 9 of 10 runs | Yes |
| Course video 5 (white track) | Lane found in 97% of the frames | 95% | Yes |
| Course video 5, 20 frames checked by eye | 19 correct | 19 | Yes |
| Course video 5, slowest 5% of the frames | Above 40.7 ms (average 28.5 ms) | Below 40 ms | No, slightly over |
| Real car, white track at home (27 Dec) | Full lap in about 34 s, inside the lane | 1 lap in under 60 s | Yes |
| Real car, class track, white (28 Dec, 20:23) | 4 laps in 58 s: 14.5, 13.8, 14.5 and 14.9 s. The side of the car went over a border for 1 to 3.5 s in each lap | 1 lap in under 60 s, inside the lane | Time: yes. Lane: not fully |
| Real car, pink track (27 Dec) | About 70 s of driving without help, then left the lane in a sharp turn | 1 lap in under 60 s | Not yet |

Recordings are in the [Google Drive folder](https://drive.google.com/drive/folders/1REVPQRWoR-CYgF4yl0znn4Ak_pCNh8rW?usp=sharing).

This is the path of the car in the 4 laps on the class track, measured from the video that we took from above (red, green, blue and orange are laps 1 to 4):

<img src="img/class_track_path.png" alt="The path of the car in four laps on the class track" width="330">

The car never drove off the track, but it was not perfect: in every lap the side of the car was over a border line for a short time. We measured this from the video: about 2 seconds in lap 1, 3.5 seconds in lap 2, 1.5 seconds in lap 3 and 1 second in lap 4. In laps 2 and 3 the center of the car reached the line. This run used `--track white --throttle 146 --steer 127`.

The 34 seconds of the first lap at home were measured from a phone video, so they can be off by about a second. That lap was also driven with `--track white --throttle 146 --steer 127`. The full test method is in [test_plan.md](test_plan.md).

## What was difficult

**The pink track.** The detection was tuned on white tracks, and at first it found almost nothing on the pink one. The pink color was stronger than we expected, the dashes were longer and the camera was tilted. We gave this track its own settings in `src/car/car_lane.py`.

**Getting a car and a track.** It was hard to get a car and a surface to practice on. Cars were limited, and every surface was different: its color, the length of the dashes and the shape of the turns. Settings that worked on one track did not always work on the next one.

**Sharp turns.** In a sharp turn the dashed line leaves the picture. The program then mistook the lines between the floor tiles for the lane, the wheel straightened and the car drove out. Now only marks on the paper count, and the car keeps turning for a moment when the line disappears. This is the same recording from the car, before and after the change:

| | Before | After |
|---|---|---|
| Lane found (dashes or border) | 87.1% | 92.8% |
| Lane lost | 12.6% | 6.9% |

Part of this recording was made while we were holding the car, so some of the lost frames are correct.

**Late video.** The picture reaches the computer a few tenths of a second late. By then the car has already turned a little, so the program corrected the same mistake twice and the car swung from side to side. On the white track the program now remembers its last commands and takes them into account (`src/car/car_controller.py`). Together with the full steering range, this gave us the first full lap.

**The speed keeps changing.** On the class track the car left the lane again and again. We measured the recordings and found three reasons:

- The delay is about 0.7 seconds, twice as long as we thought. In this time the car also moves forward, and the program did not count that.
- The speed depends on the battery and on the motor power. In one run the car was twice as slow as in the run before it, so the program turned too early and drove onto the inner line.
- Far away, a piece of the border sometimes looked like the next dash, and the car turned to the wrong side.

Now the program calculates where the car is at this moment and aims from there. It measures the real speed while driving, from how fast the room turns in the picture. It trusts only the near part of the line, remembers what it saw a moment ago, and corrects small errors gently. After these changes the car drove the 4 laps. The steps are listed in [test_plan.md](test_plan.md).

## What does not work well yet

- Our car turns left less sharply than right, and the turns of the class track are close to its limit. It drives better clockwise. We did not complete a lap in the other direction.
- With this version we have one full minute without help. The runs before it, with older settings, had to be stopped or helped.
- After this run we measured the camera again, by comparing a run with the video from above. The branch `smoother` has the new values. With them the car drives more smoothly: in two runs it drove a full minute without help (2 full laps and most of a third one). But it still touches the inner line in the sharpest turn, it was slower, and in two other runs it left the lane. So the main version is still the one that drove the 4 laps.
- On the pink track the car was slow: we estimate a lap would take about 3.5 minutes at the speed we used.
- We have not completed a lap on the pink track. The fix for sharp turns was checked on a recording from that track, but the car has not driven there again since.

## What we would do differently

We would practice on different tracks from the beginning. We tuned the detection on white tracks, so the pink track surprised us late in the project. Testing several colors, dash lengths and turns early would have shown us these problems much sooner.
