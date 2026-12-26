import json
import os
import sys
import ctypes
import urllib.parse
import urllib.request
import tkinter as tk
from tkinter import ttk, messagebox, colorchooser
from pathlib import Path
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

APP_NAME = "CitySide Dashboard"
APP_DIR = Path(os.environ.get("APPDATA", str(Path.home()))) / "CitySideDashboard"
APP_DIR.mkdir(parents=True, exist_ok=True)
DATA_FILE = APP_DIR / "settings.json"

DEFAULTS = {
    "city": "Ghaziabad",
    "country": "India",
    "theme": "Light",
    "accent": "#2563EB",
    "opacity": 0.97,
    "always_on_top": True,
    "start_x": None,
    "start_y": None,
    "tasks": [],
    "note": ""
}
try:
    settings = json.loads(DATA_FILE.read_text(encoding="utf-8"))
except Exception:
    settings = {}
for k, v in DEFAULTS.items():
    settings.setdefault(k, v)

def save_settings():
    try:
        DATA_FILE.write_text(json.dumps(settings, ensure_ascii=False, indent=2), encoding="utf-8")
    except OSError:
        pass

def http_json(url, timeout=12):
    req = urllib.request.Request(url, headers={"User-Agent": "CitySideDashboard/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))

def battery_status():
    # Windows GetSystemPowerStatus; no third-party package required.
    class SYSTEM_POWER_STATUS(ctypes.Structure):
        _fields_ = [
            ("ACLineStatus", ctypes.c_byte),
            ("BatteryFlag", ctypes.c_byte),
            ("BatteryLifePercent", ctypes.c_byte),
            ("Reserved1", ctypes.c_byte),
            ("BatteryLifeTime", ctypes.c_ulong),
            ("BatteryFullLifeTime", ctypes.c_ulong),
        ]
    s = SYSTEM_POWER_STATUS()
    if ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(s)):
        if s.BatteryLifePercent <= 100:
            charging = " · Charging" if s.ACLineStatus == 1 else ""
            return f"{s.BatteryLifePercent}%{charging}"
        if s.BatteryFlag == 128:
            return "No battery detected"
    return "Unavailable"

def weather_for(city, country):
    query = urllib.parse.urlencode({"name": f"{city} {country}".strip(), "count": 1, "language": "en", "format": "json"})
    geo = http_json("https://geocoding-api.open-meteo.com/v1/search?" + query)
    results = geo.get("results") or []
    if not results:
        raise ValueError("Couldn't find that city. Check the city and country in Settings.")
    place = results[0]
    lat, lon = place["latitude"], place["longitude"]
    params = urllib.parse.urlencode({
        "latitude": lat, "longitude": lon,
        "current": "temperature_2m,relative_humidity_2m,apparent_temperature,weather_code,wind_speed_10m",
        "daily": "temperature_2m_max,temperature_2m_min",
        "timezone": "auto", "forecast_days": 1
    })
    data = http_json("https://api.open-meteo.com/v1/forecast?" + params)
    current = data.get("current", {})
    daily = data.get("daily", {})
    code = current.get("weather_code", -1)
    descriptions = {
        0:"Clear sky",1:"Mainly clear",2:"Partly cloudy",3:"Overcast",
        45:"Fog",48:"Rime fog",51:"Light drizzle",53:"Drizzle",55:"Heavy drizzle",
        61:"Light rain",63:"Rain",65:"Heavy rain",71:"Light snow",73:"Snow",
        75:"Heavy snow",80:"Rain showers",81:"Rain showers",82:"Heavy showers",
        95:"Thunderstorm",96:"Thunderstorm with hail",99:"Thunderstorm with hail"
    }
    return {
        "place": f'{place.get("name", city)}, {place.get("country", country)}',
        "temp": round(current.get("temperature_2m", 0)),
        "feels": round(current.get("apparent_temperature", 0)),
        "humidity": current.get("relative_humidity_2m", "--"),
        "wind": current.get("wind_speed_10m", "--"),
        "desc": descriptions.get(code, "Current conditions"),
        "high": round((daily.get("temperature_2m_max") or [0])[0]),
        "low": round((daily.get("temperature_2m_min") or [0])[0]),
    }

def man_city_fixtures():
    # ESPN's public scoreboard endpoint; no API key required.
    # Fetches upcoming and recent Manchester City fixtures in the English Premier League.
    url = "https://site.api.espn.com/apis/site/v2/sports/soccer/eng.1/teams/382/schedule"
    data = http_json(url)
    events = data.get("events", [])
    now = datetime.now(timezone.utc)
    parsed = []
    for event in events:
        try:
            comp = (event.get("competitions") or [{}])[0]
            date_text = event.get("date") or comp.get("date")
            dt = datetime.fromisoformat(date_text.replace("Z", "+00:00"))
            competitors = comp.get("competitors", [])
            opponent = "Opponent TBC"
            home_away = ""
            for c in competitors:
                team = c.get("team", {})
                if "manchester" not in team.get("displayName", "").lower() and team.get("id") != "382":
                    opponent = team.get("displayName", opponent)
                    home_away = "Home" if c.get("homeAway") == "away" else "Away"
            status = ((comp.get("status") or {}).get("type") or {}).get("detail", "")
            parsed.append((dt, opponent, home_away, status))
        except Exception:
            continue
    upcoming = [x for x in parsed if x[0] >= now]
    if not upcoming:
        upcoming = sorted(parsed, key=lambda x: abs((x[0]-now).total_seconds()))[:5]
    upcoming.sort(key=lambda x: x[0])
    return upcoming[:5]

LIGHT = {"bg":"#F3F5F8","panel":"#FFFFFF","text":"#202630","muted":"#6B7280","line":"#E4E8EF","field":"#F7F8FA"}
DARK  = {"bg":"#111827","panel":"#1F2937","text":"#F9FAFB","muted":"#AAB4C3","line":"#374151","field":"#111827"}

root = tk.Tk()
root.title(APP_NAME)
root.geometry("390x900")
root.minsize(350, 650)
root.resizable(True, True)
root.attributes("-topmost", bool(settings["always_on_top"]))
try:
    root.attributes("-alpha", float(settings["opacity"]))
except tk.TclError:
    pass

sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
x = settings.get("start_x")
y = settings.get("start_y")
root.geometry(f"390x900+{x if x is not None else sw-420}+{y if y is not None else 35}")

palette = DARK if settings["theme"] == "Dark" else LIGHT
accent = settings["accent"]
FONT = ("Segoe UI", 10)
BOLD = ("Segoe UI Semibold", 10)
BIG = ("Segoe UI Light", 34)

def apply_theme():
    global palette
    palette = DARK if settings["theme"] == "Dark" else LIGHT
    root.configure(bg=palette["bg"])
    for widget in root.winfo_children():
        recolor(widget)
    try:
        root.attributes("-alpha", float(settings["opacity"]))
    except tk.TclError:
        pass

def recolor(w):
    try:
        cls = w.winfo_class()
        if cls in ("Frame", "Labelframe"):
            w.configure(bg=palette["panel"])
        elif cls == "Label":
            # preserve accent and semantic colours for special labels
            old = str(w.cget("fg"))
            if old not in ("#16845B", "#DC8B19", accent):
                w.configure(bg=palette["panel"], fg=palette["text"])
        elif cls in ("Text", "Entry"):
            w.configure(bg=palette["field"], fg=palette["text"], insertbackground=palette["text"])
        elif cls in ("Checkbutton",):
            w.configure(bg=palette["panel"], fg=palette["text"], activebackground=palette["panel"])
        for child in w.winfo_children():
            recolor(child)
    except tk.TclError:
        pass

def panel(parent, pad=14):
    outer = tk.Frame(parent, bg=palette["panel"], highlightbackground=palette["line"], highlightthickness=1)
    outer.pack(fill="x", padx=14, pady=(0, 10))
    inner = tk.Frame(outer, bg=palette["panel"])
    inner.pack(fill="both", expand=True, padx=pad, pady=pad)
    return inner

# Scrollable right-side panel
canvas = tk.Canvas(root, bg=palette["bg"], highlightthickness=0, bd=0)
scroll = ttk.Scrollbar(root, orient="vertical", command=canvas.yview)
canvas.pack(side="left", fill="both", expand=True)
scroll.pack(side="right", fill="y")
canvas.configure(yscrollcommand=scroll.set)
content = tk.Frame(canvas, bg=palette["bg"])
window_id = canvas.create_window((0,0), window=content, anchor="nw")
content.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
canvas.bind("<Configure>", lambda e: canvas.itemconfigure(window_id, width=e.width))
def wheel(event):
    canvas.yview_scroll(int(-1*(event.delta/120)), "units")
canvas.bind_all("<MouseWheel>", wheel)

# Header + drag support
header = tk.Frame(content, bg=palette["bg"])
header.pack(fill="x", padx=17, pady=(15,12))
tk.Label(header, text="CITYSIDE  /  PERSONAL", bg=palette["bg"], fg=palette["muted"], font=("Segoe UI Semibold",8)).pack(anchor="w")
tk.Label(header, text="Your day, at a glance", bg=palette["bg"], fg=palette["text"], font=("Segoe UI Semibold",16)).pack(anchor="w", pady=(3,0))
tk.Label(header, text="Drag this header to move the panel", bg=palette["bg"], fg=palette["muted"], font=("Segoe UI",8)).pack(anchor="w", pady=(3,0))

drag = {"x":0,"y":0}
def drag_start(e):
    drag["x"], drag["y"] = e.x_root-root.winfo_x(), e.y_root-root.winfo_y()
def drag_move(e):
    nx, ny = e.x_root-drag["x"], e.y_root-drag["y"]
    root.geometry(f"+{nx}+{ny}")
    settings["start_x"], settings["start_y"] = nx, ny
def drag_end(e):
    save_settings()
for w in header.winfo_children():
    w.bind("<ButtonPress-1>", drag_start)
    w.bind("<B1-Motion>", drag_move)
    w.bind("<ButtonRelease-1>", drag_end)

# Clock
clock = panel(content)
clock_time = tk.Label(clock, text="", bg=palette["panel"], fg=palette["text"], font=BIG)
clock_time.pack(anchor="w")
clock_date = tk.Label(clock, text="", bg=palette["panel"], fg=palette["muted"], font=FONT)
clock_date.pack(anchor="w")
tk.Label(clock, text="LOCAL TIME", bg=palette["panel"], fg=palette["muted"], font=("Segoe UI Semibold",8)).pack(anchor="w", pady=(8,0))
def tick():
    now = datetime.now()
    clock_time.config(text=now.strftime("%I:%M %p").lstrip("0"))
    clock_date.config(text=now.strftime("%A, %d %B %Y"))
    root.after(1000, tick)
tick()

# Weather
weather_panel = panel(content)
weather_head = tk.Frame(weather_panel, bg=palette["panel"]); weather_head.pack(fill="x")
tk.Label(weather_head, text="Weather", bg=palette["panel"], fg=palette["text"], font=BOLD).pack(side="left")
weather_refresh = tk.Label(weather_head, text="↻ Refresh", bg=palette["panel"], fg=accent, font=FONT, cursor="hand2")
weather_refresh.pack(side="right")
weather_main = tk.Label(weather_panel, text="Loading weather…", bg=palette["panel"], fg=palette["text"], font=("Segoe UI Semibold",22))
weather_main.pack(anchor="w", pady=(8,0))
weather_desc = tk.Label(weather_panel, text="", bg=palette["panel"], fg=palette["muted"], font=FONT)
weather_desc.pack(anchor="w")
weather_details = tk.Label(weather_panel, text="", bg=palette["panel"], fg=palette["muted"], font=("Segoe UI",9))
weather_details.pack(anchor="w", pady=(5,0))
weather_place = tk.Label(weather_panel, text="", bg=palette["panel"], fg=palette["muted"], font=("Segoe UI",8))
weather_place.pack(anchor="w", pady=(5,0))
def update_weather():
    weather_main.config(text="Updating…")
    def work():
        try:
            result = weather_for(settings["city"], settings["country"])
            def show():
                weather_main.config(text=f'{result["temp"]}°C')
                weather_desc.config(text=f'{result["desc"]}  ·  Feels like {result["feels"]}°C')
                weather_details.config(text=f'High {result["high"]}°  Low {result["low"]}°  ·  Humidity {result["humidity"]}%  ·  Wind {result["wind"]} km/h')
                weather_place.config(text=result["place"])
            root.after(0, show)
        except Exception as e:
            root.after(0, lambda: weather_main.config(text="Weather unavailable"))
            root.after(0, lambda: weather_desc.config(text=str(e)[:100]))
    import threading
    threading.Thread(target=work, daemon=True).start()
weather_refresh.bind("<Button-1>", lambda e: update_weather())
update_weather()
root.after(15*60*1000, update_weather)

# Battery
battery = panel(content)
tk.Label(battery, text="Laptop battery", bg=palette["panel"], fg=palette["text"], font=BOLD).pack(anchor="w")
battery_value = tk.Label(battery, text="Checking…", bg=palette["panel"], fg=accent, font=("Segoe UI Semibold",20))
battery_value.pack(anchor="w", pady=(5,0))
def update_battery():
    battery_value.config(text=battery_status())
    root.after(30_000, update_battery)
update_battery()

# Manchester City fixtures + live match / goal notifications
football = panel(content)
fhead = tk.Frame(football, bg=palette["panel"]); fhead.pack(fill="x")
tk.Label(fhead, text="Manchester City", bg=palette["panel"], fg=palette["text"], font=BOLD).pack(side="left")
tk.Label(fhead, text="CITY ALERTS", bg=palette["panel"], fg=palette["muted"], font=("Segoe UI Semibold",8)).pack(side="right")
tk.Label(football, text="Upcoming fixtures and live match updates", bg=palette["panel"], fg=palette["muted"], font=("Segoe UI",9)).pack(anchor="w", pady=(3,8))
fixture_rows = tk.Frame(football, bg=palette["panel"]); fixture_rows.pack(fill="x")
fixture_status = tk.Label(football, text="Loading Manchester City fixtures…", bg=palette["panel"], fg=palette["muted"], font=("Segoe UI",8))
fixture_status.pack(anchor="w", pady=(7,0))
alert_var = tk.BooleanVar(value=bool(settings.get("match_alerts", True)))
def notify_windows(title, message):
    """Show a Windows toast. If toast support is unavailable, show an in-app fallback."""
    try:
        from winotify import Notification, audio
        toast = Notification(app_id="CitySide Dashboard", title=title, msg=message, duration="short")
        toast.set_audio(audio.Default, loop=False)
        toast.show()
    except Exception:
        try:
            root.after(0, lambda: messagebox.showinfo(title, message))
        except Exception:
            pass

tk.Checkbutton(football, text="Enable match and goal notifications", variable=alert_var,
               command=lambda: (settings.update(match_alerts=alert_var.get()), save_settings()),
               bg=palette["panel"], fg=palette["text"], activebackground=palette["panel"],
               selectcolor=palette["panel"], font=("Segoe UI",9)).pack(anchor="w", pady=(8,0))

def parse_event(event):
    try:
        comp = (event.get("competitions") or [{}])[0]
        date_text = event.get("date") or comp.get("date")
        dt = datetime.fromisoformat(date_text.replace("Z", "+00:00"))
        competitors = comp.get("competitors", [])
        city_comp = None
        opponent = "Opponent TBC"
        city_home = None
        scores = {}
        for c in competitors:
            team = c.get("team", {})
            name = team.get("displayName", "")
            alias = team.get("abbreviation", "")
            is_city = ("manchester city" in name.lower()) or alias.upper() in ("MCI", "MNC")
            score = c.get("score")
            try:
                scores["city" if is_city else "opponent"] = int(score) if score is not None else 0
            except (ValueError, TypeError):
                scores["city" if is_city else "opponent"] = 0
            if is_city:
                city_comp = c
                city_home = c.get("homeAway") == "home"
            else:
                opponent = name or opponent
        status_obj = (comp.get("status") or {}).get("type") or {}
        status = status_obj.get("detail") or status_obj.get("shortDetail") or "Scheduled"
        state = status_obj.get("state", "pre")
        return {
            "id": str(event.get("id") or comp.get("id") or ""),
            "date": dt, "opponent": opponent,
            "venue": "Home" if city_home else "Away",
            "city_score": scores.get("city", 0),
            "opp_score": scores.get("opponent", 0),
            "status": status, "state": state,
        }
    except Exception:
        return None

def fetch_city_events():
    schedule_url = "https://site.api.espn.com/apis/site/v2/sports/soccer/eng.1/teams/manchester-city/schedule"
    schedule = http_json(schedule_url)
    events = schedule.get("events", [])
    # Include today's scoreboard as well, because live games can be surfaced there first.
    today = datetime.now().astimezone().strftime("%Y%m%d")
    scoreboard_url = "https://site.api.espn.com/apis/site/v2/sports/soccer/eng.1/scoreboard?dates=" + today
    try:
        board = http_json(scoreboard_url)
        known = {str(e.get("id")) for e in events}
        for e in board.get("events", []):
            comp = (e.get("competitions") or [{}])[0]
            teams = [c.get("team", {}).get("displayName", "").lower() for c in comp.get("competitors", [])]
            if any("manchester city" in t for t in teams) and str(e.get("id")) not in known:
                events.append(e)
    except Exception:
        pass
    parsed = [p for p in (parse_event(e) for e in events) if p]
    return parsed

def update_city_panel():
    fixture_status.config(text="Checking fixtures and live score…")
    def work():
        try:
            events = fetch_city_events()
            now = datetime.now().astimezone()
            upcoming = sorted([g for g in events if g["date"].astimezone() >= now and g["state"] == "pre"],
                              key=lambda g: g["date"])
            live = [g for g in events if g["state"] == "in"]
            finished = sorted([g for g in events if g["state"] == "post"],
                              key=lambda g: g["date"], reverse=True)

            # Match reminders: 24 hours and 60 minutes before kick-off.
            if settings.get("match_alerts", True):
                sent = settings.setdefault("sent_match_reminders", [])
                for game in upcoming[:4]:
                    mins = (game["date"].astimezone() - now).total_seconds() / 60
                    reminder_windows = []
                    if 23*60 <= mins <= 24*60:
                        reminder_windows.append("tomorrow")
                    if 0 < mins <= 60:
                        reminder_windows.append("in about an hour")
                    for label in reminder_windows:
                        key = f'{game["id"]}:{label}'
                        if key not in sent:
                            notify_windows("Manchester City match reminder",
                                           f'City vs {game["opponent"]} kicks off {label} ({game["venue"]}).')
                            sent.append(key)
                            sent = sent[-80:]
                            settings["sent_match_reminders"] = sent
                            save_settings()

            # Goal alerts: compare live City score with the last observed score.
            previous = settings.setdefault("live_scores", {})
            for game in live:
                gid = game["id"]
                old = previous.get(gid)
                current = game["city_score"]
                if old is not None and current > int(old) and settings.get("match_alerts", True):
                    notify_windows("GOAL! Manchester City",
                                   f'City {current} - {game["opp_score"]} {game["opponent"]}')
                previous[gid] = current
            # Keep a baseline for recently observed fixtures; do not alert for old completed games.
            for game in finished[:3]:
                previous.pop(game["id"], None)
            settings["live_scores"] = previous
            save_settings()

            display = (live + upcoming + finished[:1])[:5]
            def show():
                for child in fixture_rows.winfo_children():
                    child.destroy()
                if not display:
                    fixture_status.config(text="No Manchester City fixtures returned. Check your internet connection.")
                    return
                for game in display:
                    row = tk.Frame(fixture_rows, bg=palette["panel"])
                    row.pack(fill="x", pady=5)
                    local_dt = game["date"].astimezone()
                    date_text = local_dt.strftime("%d %b")
                    tk.Label(row, text=date_text, bg=palette["panel"], fg=accent, font=BOLD, width=7, anchor="w").pack(side="left")
                    details = tk.Frame(row, bg=palette["panel"]); details.pack(side="left", fill="x", expand=True)
                    if game["state"] == "in":
                        title = f'LIVE  City {game["city_score"]} - {game["opp_score"]} {game["opponent"]}'
                        sub = game["status"]
                    elif game["state"] == "post":
                        title = f'FT  City {game["city_score"]} - {game["opp_score"]} {game["opponent"]}'
                        sub = game["status"]
                    else:
                        title = f'vs {game["opponent"]}'
                        sub = f'{game["venue"]}  ·  {local_dt.strftime("%I:%M %p").lstrip("0")}'
                    tk.Label(details, text=title, bg=palette["panel"], fg=palette["text"], font=FONT, anchor="w").pack(anchor="w")
                    tk.Label(details, text=sub, bg=palette["panel"], fg=palette["muted"], font=("Segoe UI",8), anchor="w").pack(anchor="w")
                fixture_status.config(text="Live score checks every 30 seconds · fixtures from ESPN")
            root.after(0, show)
        except Exception:
            root.after(0, lambda: fixture_status.config(text="Could not load City updates. Check your internet connection."))
    import threading
    threading.Thread(target=work, daemon=True).start()

update_city_panel()
root.after(30_000, update_city_panel)
root.after(6*60*60*1000, update_city_panel)

# Tasks retained
tasks_card = panel(content)
task_head = tk.Frame(tasks_card, bg=palette["panel"]); task_head.pack(fill="x")
tk.Label(task_head, text="Today’s tasks", bg=palette["panel"], fg=palette["text"], font=BOLD).pack(side="left")
task_count = tk.Label(task_head, text="", bg=palette["panel"], fg=palette["muted"], font=("Segoe UI",8)); task_count.pack(side="right")
task_entry_row = tk.Frame(tasks_card, bg=palette["panel"]); task_entry_row.pack(fill="x", pady=(8,7))
task_entry = tk.Entry(task_entry_row, font=FONT, relief="flat", bg=palette["field"], fg=palette["text"], insertbackground=palette["text"])
task_entry.pack(side="left", fill="x", expand=True, ipady=7, padx=(0,6))
task_list = tk.Frame(tasks_card, bg=palette["panel"]); task_list.pack(fill="x")
def render_tasks():
    for child in task_list.winfo_children(): child.destroy()
    tasks = settings["tasks"]
    task_count.config(text=f'{sum(not t.get("done") for t in tasks)} remaining')
    for i, task in enumerate(tasks):
        row = tk.Frame(task_list, bg=palette["panel"]); row.pack(fill="x", pady=2)
        var = tk.BooleanVar(value=task.get("done",False))
        def toggle(idx=i, v=var):
            settings["tasks"][idx]["done"] = v.get(); save_settings(); render_tasks()
        tk.Checkbutton(row, variable=var, command=toggle, bg=palette["panel"], activebackground=palette["panel"], selectcolor=palette["panel"], relief="flat").pack(side="left")
        tk.Label(row, text=task.get("text",""), bg=palette["panel"], fg=palette["muted"] if task.get("done") else palette["text"], font=FONT, anchor="w").pack(side="left", fill="x", expand=True)
        tk.Button(row, text="×", command=lambda idx=i: (settings["tasks"].pop(idx), save_settings(), render_tasks()), bg=palette["panel"], fg=palette["muted"], relief="flat", bd=0).pack(side="right")
    if not tasks:
        tk.Label(task_list, text="Add something you want to get done.", bg=palette["panel"], fg=palette["muted"], font=("Segoe UI",9)).pack(anchor="w")
def add_task(event=None):
    value=task_entry.get().strip()
    if value:
        settings["tasks"].append({"text":value,"done":False}); task_entry.delete(0,"end"); save_settings(); render_tasks()
tk.Button(task_entry_row, text="Add", command=add_task, bg=accent, fg="white", activebackground=accent, relief="flat", bd=0, padx=10, pady=6).pack(side="right")
task_entry.bind("<Return>", add_task); render_tasks()

# Notes
notes_card = panel(content)
tk.Label(notes_card, text="Quick notes", bg=palette["panel"], fg=palette["text"], font=BOLD).pack(anchor="w")
notes = tk.Text(notes_card, height=5, wrap="word", font=FONT, bg=palette["field"], fg=palette["text"], relief="flat", padx=8, pady=7, insertbackground=palette["text"])
notes.pack(fill="x", pady=(7,0)); notes.insert("1.0", settings["note"])
note_job = None
def save_note(event=None):
    global note_job
    if note_job: root.after_cancel(note_job)
    def persist():
        settings["note"] = notes.get("1.0","end-1c"); save_settings()
    note_job = root.after(500,persist)
notes.bind("<KeyRelease>", save_note); notes.bind("<FocusOut>", save_note)

# Settings
settings_card = panel(content)
tk.Label(settings_card, text="Widget settings", bg=palette["panel"], fg=palette["text"], font=BOLD).pack(anchor="w")
def setting_row(label):
    r=tk.Frame(settings_card,bg=palette["panel"]); r.pack(fill="x",pady=(8,2))
    tk.Label(r,text=label,bg=palette["panel"],fg=palette["muted"],font=("Segoe UI",9)).pack(side="left")
    return r
city_row=setting_row("Weather city")
city_var=tk.StringVar(value=settings["city"])
city_entry=tk.Entry(city_row,textvariable=city_var,width=13,relief="flat",bg=palette["field"],fg=palette["text"]); city_entry.pack(side="right",ipady=4)
country_row=setting_row("Country")
country_var=tk.StringVar(value=settings["country"])
country_entry=tk.Entry(country_row,textvariable=country_var,width=13,relief="flat",bg=palette["field"],fg=palette["text"]); country_entry.pack(side="right",ipady=4)
def save_location():
    settings["city"]=city_var.get().strip() or "Ghaziabad"
    settings["country"]=country_var.get().strip() or "India"
    save_settings(); update_weather()
tk.Button(settings_card,text="Save location & refresh weather",command=save_location,bg=accent,fg="white",relief="flat",bd=0,pady=6).pack(fill="x",pady=(7,2))

theme_row=setting_row("Theme")
theme_var=tk.StringVar(value=settings["theme"])
theme_box=ttk.Combobox(theme_row,textvariable=theme_var,values=["Light","Dark"],state="readonly",width=11); theme_box.pack(side="right")
def change_theme(event=None):
    settings["theme"]=theme_var.get(); save_settings()
    messagebox.showinfo("Theme changed","Please restart the dashboard to apply the theme everywhere.")
theme_box.bind("<<ComboboxSelected>>",change_theme)

opacity_row=setting_row("Transparency")
opacity_var=tk.DoubleVar(value=float(settings["opacity"]))
opacity_scale=tk.Scale(settings_card,from_=0.75,to=1.0,resolution=0.01,orient="horizontal",variable=opacity_var,showvalue=True,bg=palette["panel"],fg=palette["text"],highlightthickness=0,command=lambda v: (settings.update(opacity=float(v)), root.attributes("-alpha",float(v)), save_settings()))
opacity_scale.pack(fill="x")

top_var=tk.BooleanVar(value=bool(settings["always_on_top"]))
def top_changed():
    settings["always_on_top"]=top_var.get(); root.attributes("-topmost",top_var.get()); save_settings()
tk.Checkbutton(settings_card,text="Keep widget on top",variable=top_var,command=top_changed,bg=palette["panel"],fg=palette["text"],activebackground=palette["panel"],selectcolor=palette["panel"],font=("Segoe UI",9)).pack(anchor="w",pady=(7,0))

tk.Label(content,text="Weather: Open-Meteo  ·  Football: ESPN  ·  Personal data stored on this PC",bg=palette["bg"],fg=palette["muted"],font=("Segoe UI",7),wraplength=340).pack(padx=16,pady=(0,14))

def on_close():
    settings["start_x"], settings["start_y"] = root.winfo_x(), root.winfo_y()
    settings["note"] = notes.get("1.0","end-1c")
    save_settings()
    root.destroy()
root.protocol("WM_DELETE_WINDOW", on_close)

root.mainloop()
