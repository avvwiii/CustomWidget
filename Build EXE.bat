@echo off
setlocal
cd /d "%~dp0"
echo Building CitySide Dashboard for Windows...
py -m pip install --upgrade pip
py -m pip install pyinstaller winotify
if errorlevel 1 goto error
py -m PyInstaller --noconfirm --clean --onefile --windowed --name CitySideDashboard dashboard.py
if errorlevel 1 goto error
echo.
echo Build complete: dist\CitySideDashboard.exe
echo You can copy this EXE anywhere. Your settings are stored in %%APPDATA%%\CitySideDashboard
pause
exit /b 0
:error
echo.
echo Build failed. Make sure Python is installed on the build computer and internet is available.
pause
exit /b 1
