@echo off
cd /d "%~dp0"
echo Connect this computer to the car's WiFi first.
echo   1 = white track
echo   2 = pink track
choice /c 12 /m "Track"
if errorlevel 2 goto pink
python src\app\server.py --car --track white --throttle 146 --steer 127
goto end
:pink
python src\app\server.py --car --throttle 138 --steer 127
:end
pause
