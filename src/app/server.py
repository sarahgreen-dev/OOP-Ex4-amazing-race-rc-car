"""Smartphone web app: start and stop a race and watch it live.

Usage: python src/app/server.py video.mp4       a recorded video
       python src/app/server.py --car           the real car (connect to its WiFi first)
Then open the address it prints, on this computer or on a connected phone.
"""
import argparse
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

    @app.before_request
    def phone_is_here():
        race.phone_seen = time.perf_counter()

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


def my_addresses():
    """All the network addresses of this computer (WiFi, USB cable to a phone...)."""
    try:
        found = socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET)
    except OSError:
        return []
    return sorted({a[4][0] for a in found if not a[4][0].startswith("127.")})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("video", nargs="?", help="a recorded video")
    parser.add_argument("--car", action="store_true", help="drive the real car")
    parser.add_argument("--throttle", type=int, default=138, help="motor power, at most 170")
    parser.add_argument("--steer", type=int, default=64, help="how far the wheels turn, at most 127")
    parser.add_argument("--boost", type=int, default=0, help="extra motor power in turns")
    parser.add_argument("--track", choices=["auto", "white"], default="auto",
                        help="the track and its steering")
    args = parser.parse_args()
    if args.car == bool(args.video):
        parser.error("give a video file or --car")
    if args.car:
        from app.live_race import LiveRace
        race = LiveRace(args.throttle, args.steer, track=args.track, boost=args.boost)
    elif Path(args.video).is_file():
        race = Race(args.video)
    else:
        sys.exit(f"Cannot find the video: {args.video}")
    print(f"\n  On this computer: http://localhost:{PORT}")
    for address in my_addresses():
        print(f"  On your phone, try: http://{address}:{PORT}")
    print("  To close: Ctrl+C\n")
    create_app(race).run(host="0.0.0.0", port=PORT, threaded=True)
