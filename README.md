# CitySide Dashboard (Windows 11)

A right-side, tall, floating personal dashboard. This version keeps the original clock, date, tasks and notes, and adds:
- Live weather (temperature, feels-like, condition, high/low, humidity, wind)
- Laptop battery percentage and charging state
- Manchester City upcoming Premier League fixtures
- Right-side initial placement, draggable header, scrollable panel
- Keep-on-top, adjustable transparency, light/dark theme setting
- Persistent tasks, notes, location and widget settings

## Build a standalone EXE (no Python needed on the laptop that runs it)

**Important:** Windows EXE files must be built on Windows. This package includes a one-click build script.

1. On a Windows build computer, install Python 3 from https://www.python.org/downloads/windows/ (only the build computer needs Python).
2. Extract this ZIP.
3. Double-click `Build EXE.bat`.
4. Wait for the build to finish.
5. Your standalone file will be at `dist\CitySideDashboard.exe`.
6. Copy that EXE to the target Windows 11 laptop and double-click it. Python is not required on the target laptop.

## Run without building
If Python is installed, double-click `Run Dashboard.bat`.

## Start with Windows
Press `Win + R`, enter `shell:startup`, and put a shortcut to `CitySideDashboard.exe` in that folder.

## Notes
- Weather uses Open-Meteo's public geocoding and forecast APIs; set your city and country in Widget settings.
- Manchester City fixtures are fetched from ESPN's public soccer schedule endpoint. The current version shows upcoming Premier League fixtures.
- Internet is needed for weather and fixture updates. The clock, tasks, notes and battery indicator work locally.
- Battery percentage is read from Windows. On a desktop without a battery, it reports that no battery is detected.
- Personal settings, tasks and notes are stored locally under `%APPDATA%\CitySideDashboard\settings.json`.
- The app does not include a bundled logo or club crest.


## Build the EXE without installing Python on your laptop (GitHub cloud build)

If you do not want Python installed on the Windows laptop at all, you can build the EXE on GitHub's hosted Windows runner:

1. Create a new repository on GitHub.
2. Upload the contents of this folder to the repository, including the `.github/workflows/build-windows.yml` file.
3. Open the repository's **Actions** tab.
4. Select **Build Windows EXE** and click **Run workflow**.
5. When the workflow finishes, open the run and download the `CitySideDashboard-Windows` artifact.
6. Extract it and run `CitySideDashboard.exe` on your laptop.

GitHub performs the build in its own Windows environment. Python is not installed on your laptop.


## Manchester City notifications (v3)
- Upcoming-match reminders are checked periodically (24-hour and roughly 1-hour windows).
- Live City scores are checked every 30 seconds while the dashboard is running.
- A goal alert is sent when the observed live Manchester City score increases.
- Windows toast notifications use the `winotify` package, bundled into the EXE build.
- Notifications require the dashboard to be running and an internet connection. Windows notification settings must allow notifications for desktop apps.
- Score polling depends on ESPN's public scoreboard/schedule feed; third-party feeds can be delayed or change without notice.
