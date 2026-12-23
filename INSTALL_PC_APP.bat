@echo off
cd /d "%~dp0"
echo Installing ADU.EDU.ET PC app requirements...
py -3 -m pip install --upgrade pip
py -3 -m pip install -r requirements.txt pywebview pyinstaller
if errorlevel 1 goto failed
echo Building Windows desktop application...
py -3 -m PyInstaller --noconfirm --clean --onefile --windowed --name ADU_EDU_ET --add-data "templates;templates" --add-data "static;static" desktop.py
if errorlevel 1 goto failed
echo.
echo SUCCESS! Your app is in the dist folder: dist\ADU_EDU_ET.exe
echo Copy the EXE to your Windows PC and double-click it.
pause
exit /b 0
:failed
echo Build failed. Check that Python 3.10 or newer is installed and try again.
pause
exit /b 1
