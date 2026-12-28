@echo off
cd /d "%~dp0"
echo Connect this computer to the car's WiFi first.
echo   1 = white track
echo   2 = pink track
choice /c 12 /m "Track"
if errorlevel 2 (set OPTIONS=--throttle 138 --steer 127) else (set OPTIONS=--track white --throttle 146 --steer 127)
echo.
echo The app opens in the browser in a few seconds: http://localhost:8000
echo To finish, press STOP in the app and then close this window.
start "" /min cmd /c "timeout /t 5 /nobreak >nul & start http://localhost:8000"
python src\app\server.py --car %OPTIONS%
pause
