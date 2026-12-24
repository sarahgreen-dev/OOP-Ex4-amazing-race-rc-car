"""Smartphone web app: start and stop a race and watch it live.

Usage: python src/app/server.py video.mp4
Then open the address it prints, on this computer or on a phone in the same Wi-Fi.
"""
import socket
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from flask import Flask, Response, jsonify, send_file

from app.race import Race

PORT = 8000


def create_app(race):
    app = Flask(__name__)

    @app.get("/")
    def page():
        return send_file(Path(__file__).with_name("index.html"))

    @app.post("/start")
    def start():
        race.start()
        return jsonify(race.info)

    @app.post("/stop")
    def stop():
        race.stop()
        return jsonify(race.info)

    @app.get("/status")
    def status():
        return jsonify(race.info)

    @app.get("/video")
    def video():
        def pictures():
            last = None
            while True:
                if race.jpeg is not None and race.jpeg is not last:
                    last = race.jpeg
                    yield b"--pic\r\nContent-Type: image/jpeg\r\n\r\n" + last + b"\r\n"
                time.sleep(0.02)
        return Response(pictures(), mimetype="multipart/x-mixed-replace; boundary=pic")

    return app


def my_address():
    """The address of this computer in the Wi-Fi network."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect(("10.255.255.255", 1))    # sends nothing
            return s.getsockname()[0]
        except OSError:
            return "127.0.0.1"


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    if not Path(sys.argv[1]).is_file():
        sys.exit(f"Cannot find the video: {sys.argv[1]}")
    print(f"\n  On this computer: http://localhost:{PORT}")
    print(f"  On your phone:    http://{my_address()}:{PORT}   (same Wi-Fi)")
    print("  To close: Ctrl+C\n")
    create_app(Race(sys.argv[1])).run(host="0.0.0.0", port=PORT, threaded=True)
