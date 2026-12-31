# Rollmark

**AI-Powered Automated Facial Recognition Attendance System**
COMP-212L · Programming for AI Lab · BS AI Yellow · PAF-IAST

Rollmark records the first arrival for each student in a lesson. It recognises enrolled faces, flags late arrivals and lets the instructor review or correct the register. The sample class runs without a webcam.

**[Try the browser demo](https://rollmark-attendance.vercel.app/)** · [Run the Python project](#run-the-app) · [Find the code](#source-map)

This repository contains the **Python, Streamlit and SQLite** project. Start with [app.py](app.py). The optional browser demo runs JavaScript recognition on the device and stores its own class in that browser. The two editions do not share attendance records.

## Quick demonstration

Open **Take attendance → Sample group → Scan group**. Haris and Zain should check in, the third face should remain unknown, and the count should rise from 7 to 9 of 12. Scan again to see the duplicate check. Open **Reports** to confirm 75% attendance.

For the exact images and distances in the report, use the submitted ZIP. The repository includes a separate sample image that exercises the same Python code.

## Run the app

Open a terminal inside this folder. Use Python 3.11 or newer with a C++ compiler and CMake. The tested environment used Python 3.15.2. On macOS, install the Xcode Command Line Tools if necessary. Windows needs the C++ desktop build tools. The first setup needs internet access for the Python packages and pretrained models.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip cmake "setuptools<82"
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

In Windows PowerShell use `py -m venv .venv` and `.venv\Scripts\Activate.ps1` for the first two lines. On subsequent runs activate the environment and run the last line. Open the local address printed by Streamlit. Stop the server with Ctrl+C.

If the installation tries to compile dlib, allow several minutes. Check `cmake --version` and your C++ compiler if the build fails. The models package still imports `pkg_resources`, so keep the setuptools bound in requirements.txt. A deprecation warning from that package can appear on startup.

## Explore the sample class

After the first scan, try these checks with **Demo mode** on.

1. Open **Reports**. Compare the daily register with **By student** and **Trends**. CSV contains all filtered rows. Excel adds two summary sheets.
2. In **Match lab**, try 0.15, 0.52 and 0.90. Watch the visitor's label. This experiment never writes to SQLite.
3. **Reset demo** restores the sample roster. Refreshing the tab also starts a new demo session.

Each page has a **How it works** button. It opens an explanation, the page filename and the relevant functions with their current line numbers. Expand a function to see its source.

The sample covers today and the preceding ten days. Only two sample students have reference portraits. The rest have simulated manual entries. The top half of `assets/class.png` holds the two reference portraits. The scanner and Match lab use a single group image from `assets/group.png` when available, or the bottom half of `assets/class.png` otherwise. The visitor is never added to the roster.

## Take attendance for your class

- Turn **Demo mode** off. Add each student in **Students**. Use one clear front-facing portrait with permission, or choose **Manual only**. Edit can replace a portrait. Remove face preserves attendance. Remove student also deletes the student's history.
- The roster is shared across lessons. Section is a label. Give separate meetings on the same day different lesson names. In **Take attendance**, open the lesson to include the current roster. Revisiting the scanner adds new students to today's open lesson. Earlier dates are left alone.
- Select **Live camera** in a browser at the local Streamlit address. Click **Start camera**, allow camera access and leave the tab open. The camera automatically recognises faces until stopped. Use **Snapshot** for a browser photo or **Upload** for a JPG or PNG. Only scan people who have agreed. Close any other camera app first.
- Review the **Manual** list with the instructor. Undo an incorrect check-in before re-marking. A remaining empty check-in becomes absent at closing time or at midnight for an untimed lesson. Time follows the computer's local clock.
- The default cutoff is 0.52. A smaller number is stricter. For 30 minutes, repeat detections report Cooldown. Later detections report Already present. Both preserve the first time. Use the sidebar for settings.
- The optional `python saif_webcam.py` runs a separate OpenCV window against the **local classroom**, using the same rules and default settings. Use `--lesson "Lab B"` or `--camera 1` if needed. Press Q or Escape to exit. Stop the dashboard camera before starting it.

## Timed attendance

In **Take attendance → Live camera**, enable **Set attendance times**. The times use the laptop clock on the current date. Set them in increasing order. For a 9 am lab, a typical schedule is as follows.

| Time | Result |
| --- | --- |
| Before 09:00 | Scheduled. Keep the tab open. The camera waits. |
| 09:00 through 09:09 | Each first check-in is Present. |
| 09:10 through 09:29 | Each new arrival is Late and counts toward attendance. |
| From 09:30 | The camera stops. Missing check-ins become Absent. |

Click **Schedule camera** for a future start, or **Start camera** to begin now. The arrival log lists each student's first check-in, time and status. Repeated faces preserve the original time. These rules also apply to uploads, manual check-ins and the optional desktop scanner. Only the browser preview starts and stops on the timer.

Stopping the preview or leaving the page keeps the saved hours. Reopen Live camera to restart. For a correction outside the window, set new hours or switch off the timer and start an untimed session. Previously saved arrivals retain their original status. Use a different lesson name for another meeting.

The browser plays video directly. Python checks one small JPEG at a time. Labels can trail a moving face. Give each person time to appear in the arrival log, and verify the name. Camera access requires localhost or a secure browser context. Use **Snapshot** or **Manual** if the feed is unavailable.

## Data and limits

The demo lives in memory. Classroom data is stored in `data/classroom.sqlite` and stays on this machine. The file contains sensitive face vectors and attendance. Keep it private. The app does not archive uploaded portraits, camera frames or unknown faces. Exports contain names and roll numbers, so share them only with intended recipients.

Use the app on a trusted laptop. There is no login, database encryption or liveness check. A photograph could be accepted. Poor light, small faces, similar faces and pose changes can cause mistakes. Verify results manually before using them for any decision. The sample is a functional test, not a recognition accuracy study.

## Source map

The first names in filenames indicate the areas assigned in the proposal. The shared entry point is `app.py`. Each screen is under `app_pages/`. The main application logic is under `core/`.

| Area | Files | Responsibility |
| --- | --- | --- |
| Shared | `app.py` | Navigation, class selection, recognition settings |
| Saif | `saif_vision.py`, `saif_camera.py`, `saif_preview.js` | Detection, encoding, matching, video preview |
| Saif | `saif_scan.py`, `saif_lab.py`, `saif_webcam.py` | Attendance inputs, threshold trials and optional desktop scanner |
| Izaz | `izaz_student.py`, `izaz_demo.py` | Student validation and sample records |
| Izaz | `izaz_reports.py` | Attendance rates, late totals, daily trends, CSV and Excel |
| Hadia | `hadia_register.py`, `hadia_session.py` | SQLite, saved time windows, automatic attendance and arrival log |
| Hadia | `hadia_ui.py`, `hadia_overview.py`, `hadia_reports.py`, `hadia_students.py` | Shared controls, dashboard, report filters and registration |

Run `python -m unittest discover -s tests -v` in the activated environment. The tests use temporary registers, sample portraits and simulated camera input. They do not open a physical webcam or change a classroom register.
