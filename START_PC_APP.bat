@echo off
cd /d "%~dp0"
py -3 -m pip install -r requirements.txt pywebview
if errorlevel 1 pause & exit /b 1
py -3 desktop.py
pause
