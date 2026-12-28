@echo off
cd /d "%~dp0"
if exist .venv\ready goto drive

echo First time: installing. Stay on your normal internet, it takes a few minutes.
python -m venv .venv
if errorlevel 1 goto failed
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 goto failed
echo ok> .venv\ready
echo.
echo Installed.

:drive
echo.
echo Turn on the car and connect this computer to the car's WiFi.
pause
echo   1 = white track
echo   2 = pink track
choice /c 12 /m "Track"
if errorlevel 2 (set OPTIONS=--throttle 138 --steer 127) else (set OPTIONS=--track white --throttle 146 --steer 127)
echo.
echo The app opens in the browser in a few seconds: http://localhost:8000
echo To finish, press STOP in the app and then close this window.
start "" /min cmd /c "timeout /t 5 /nobreak >nul & start http://localhost:8000"
.venv\Scripts\python.exe src\app\server.py --car %OPTIONS%
pause
exit /b

:failed
echo.
echo The installation did not work. Check that Python 3 is installed (python.org)
echo and that you have internet, then open this file again.
pause
