@echo off
cd /d "%~dp0"
py dashboard.py
if errorlevel 1 (
  echo Could not start. Install Python 3 or build the EXE with Build EXE.bat.
  pause
)
