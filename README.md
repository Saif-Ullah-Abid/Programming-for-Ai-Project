# Rollmark

**AI-Powered Automated Facial Recognition Attendance System**
COMP-212L · Programming for AI Lab · BS AI Yellow · PAF-IAST

Rollmark takes attendance for one class on a local computer. It recognises enrolled faces, leaves visitors unmarked and lets the instructor correct the register. The sample class runs without a webcam.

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

## Try the sample class

1. Keep **Demo mode** on. The overview starts at 7 of 12.
2. Select **Take attendance → Sample group → Scan group**. Haris and Noor check in. The visitor stays unknown. The count becomes 9 of 12.
3. Scan again. The first two results show **Cooldown** and the total stays at 9.
4. Open **Reports**. Compare the daily register with **By student** and **Trends**. CSV contains all filtered rows. Excel adds two summary sheets.
5. In **Match lab**, try 0.20, 0.52 and 0.65. Watch the visitor's label. This experiment never writes to SQLite.
6. **Reset demo** restores the fictional roster. Refreshing the tab also starts a new demo session.

The sample covers today and the preceding ten days. Only two sample students have reference portraits. The rest have simulated manual entries. The top half of `assets/class.png` holds the two reference portraits. The scanner and Match lab use a single group image from `assets/group.png` when available, or the bottom half of `assets/class.png` otherwise. The visitor is never added to the roster.

## Take attendance for your class

- Turn **Demo mode** off. Add each student in **Students**. Use one clear front-facing portrait with permission, or choose **Manual only**. Edit can replace a portrait. Remove face preserves attendance. Remove student also deletes the student's history.
- The roster is shared across lessons. Section is a label. Give separate meetings on the same day different lesson names. In **Take attendance**, open the lesson to include the current roster. Revisiting the scanner adds new students to today's open lesson. Earlier dates are left alone.
- Select **Live camera** for the webcam attached to the machine running Python. Click **Start camera**, then **Stop camera** when finished. Use **Snapshot** for a browser photo or **Upload** for a JPG or PNG. Only scan people who have agreed. Close any other camera app first.
- Review the **Manual** list with the instructor. Undo an incorrect check-in before re-marking. Rows still waiting after midnight are reported as absent. Time follows the computer's local clock.
- The default cutoff is 0.52. A smaller number is stricter. For 30 minutes, repeat detections report Cooldown. Later detections report Already present. Both preserve the first time. Use the sidebar for settings.
- The optional `python webcam.py` runs a separate OpenCV window against the **local classroom**, using the same rules and default settings. Use `--lesson "Lab B"` or `--camera 1` if needed. Press Q or Escape to exit. Stop the dashboard camera before starting it.

## Data and limits

The demo lives in memory. Classroom data is stored in `data/classroom.sqlite` and stays on this machine. The file contains sensitive face vectors and attendance. Keep it private. The app does not archive uploaded portraits, camera frames or unknown faces. Exports contain names and roll numbers, so share them only with intended recipients.

Use the app on a trusted laptop. There is no login, database encryption or liveness check. A photograph could be accepted. Poor light, small faces, similar faces and pose changes can cause mistakes. Verify results manually before using them for any decision. The sample is a functional test, not a recognition accuracy study.

## Project structure

| File | Responsibility |
| --- | --- |
| `app.py` | Navigation, demo switch and recognition settings |
| `app_pages/` | One short script for each screen |
| `core/vision.py` | Quality checks, HOG detection, 128-value vectors, distance and labels |
| `core/register.py` | Student validation, roster, attendance rules and SQL |
| `core/reports.py` | Student rates, daily counts, distances, CSV and Excel |
| `core/demo.py` | Reproducible sample attendance and portrait inputs |
| `core/camera.py` and `core/ui.py` | Camera lifetime and shared displays |
| `webcam.py` | Optional desktop scanner |
| `tests/` | Register, face recognition and dashboard tests |

Run `python -m unittest discover -s tests -v` in the activated environment. Tests use the supplied sample images, a simulated webcam and temporary databases. No physical camera or existing classroom data is needed.
