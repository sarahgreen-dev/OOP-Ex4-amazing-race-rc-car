#!/bin/bash
# Start the app on a Mac (or Linux):  bash start_app.command
cd "$(dirname "$0")" || exit 1

if [ ! -f .venv/ready ]; then
  echo "First time: installing. Stay on your normal internet, it takes a few minutes."
  if python3 -m venv .venv && .venv/bin/python -m pip install -r requirements.txt; then
    touch .venv/ready
    echo "Installed."
  else
    echo "The installation did not work. Check that Python 3 is installed (python.org)"
    echo "and that you have internet, then run this again."
    exit 1
  fi
fi

echo
read -r -p "Turn on the car, connect this computer to the car's WiFi and press Enter. "
echo "  1 = white track"
echo "  2 = pink track"
read -r -p "Track: " track
if [ "$track" = "2" ]; then
  options="--throttle 138 --steer 127"
else
  options="--track white --throttle 146 --steer 127"
fi

echo
echo "The app opens in the browser in a few seconds: http://localhost:8000"
echo "To finish, press STOP in the app and then Ctrl+C here."
(sleep 5; open http://localhost:8000 2>/dev/null) &
.venv/bin/python src/app/server.py --car $options
