"""Tests of the web app, on a short drawn video."""
import tempfile
import time
import unittest
from pathlib import Path

import cv2

from test_lane import H, W, draw_track
from app.race import Race
from app.server import create_app


class TestApp(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.folder = Path(self.tmp.name)
        video = str(self.folder / "in.mp4")
        writer = cv2.VideoWriter(video, cv2.VideoWriter_fourcc(*"mp4v"), 25, (W, H))
        for _ in range(50):
            writer.write(draw_track())
        writer.release()
        self.race = Race(video, self.folder / "out")
        self.web = create_app(self.race).test_client()

    def tearDown(self):
        self.race.stop()
        self.tmp.cleanup()

    def test_full_race_saves_three_files(self):
        self.web.post("/start")
        self.race.thread.join(20)
        files = {p.name.split("_")[-1] for p in (self.folder / "out").iterdir()}
        self.assertEqual(self.web.get("/status").json["message"], "Finished")
        self.assertEqual(len(files), 3)
        rows = next((self.folder / "out").glob("*.csv")).read_text().splitlines()
        self.assertEqual(rows[0], "time,frame,wheel,speed")
        self.assertEqual(len(rows), 51)

    def test_stop_button(self):
        self.web.post("/start")
        time.sleep(0.5)
        answer = self.web.post("/stop").json
        self.assertEqual((answer["state"], answer["speed"], answer["message"]), ("ready", 0, "Stopped"))


if __name__ == "__main__":
    unittest.main()
