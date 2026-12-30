"""Start with python -m streamlit run app.py from the Rollmark folder."""

from datetime import date

import streamlit as st

from core.hadia_register import DEFAULT_LESSON, classroom
from core.izaz_demo import demo_faces, sample_class
from core.saif_camera import stop_camera

st.set_page_config(layout="wide", page_icon=":material/center_focus_strong:")
st.logo("assets/logo.svg", size=41, icon_image="assets/icon.svg")
# Streamlit reruns this file after a click. Session state keeps this tab's register and settings.
state = st.session_state
# Each menu item points to the Python file that draws that page.
page = st.navigation(
    {
        "Classroom": [
            st.Page(
                "app_pages/hadia_overview.py",
                title="Overview",
                icon=":material/dashboard:",
                help="Today's register and recent check-ins.",
            ),
            st.Page(
                "app_pages/saif_scan.py",
                url_path="scan",
                title="Take attendance",
                icon=":material/center_focus_strong:",
                help="Scan faces or check a student in manually.",
            ),
            st.Page(
                "app_pages/hadia_students.py",
                url_path="students",
                title="Students",
                icon=":material/group:",
                help="Add students, update portraits and review the class list.",
            ),
        ],
        "Review": [
            st.Page(
                "app_pages/hadia_reports.py",
                url_path="reports",
                title="Reports",
                icon=":material/analytics:",
                help="Inspect daily and monthly records and download the results.",
            ),
            st.Page(
                "app_pages/saif_lab.py",
                url_path="lab",
                title="Match lab",
                icon=":material/science:",
                help="Experiment with the face distance cutoff without saving attendance.",
            ),
        ],
    }
)


# Only the fictional portraits are shared in the cache.
@st.cache_data(show_spinner="Preparing the sample portraits…")
def references():
    return demo_faces()


with st.sidebar:
    # Every page uses state.book. Demo mode keeps its own temporary register in memory.
    demo = st.toggle("Demo mode", value=True, key="demo")
    if demo:
        st.caption("Sample data · this tab only")
        if st.button("Reset demo", icon=":material/restart_alt:", size="small", key="reset"):
            state.pop("sample", None)
            state.pop("lesson_name", None)
            stop_camera()
            state.pop("mode_True", None)
            state.pop("limit", None)
            state.pop("minutes", None)
        if "sample" not in state:
            state.sample = sample_class(references())
        state.book = state.sample
    else:
        st.caption("Classroom · saved locally on this computer.")
        if "local" not in state:
            state.local = classroom()
        state.book = state.local

    name = st.text_input("Active lesson", DEFAULT_LESSON, key="lesson_name", max_chars=40)
    state.lesson = " ".join(name.split()) or DEFAULT_LESSON
    with st.expander("Recognition settings", icon=":material/tune:"):
        st.slider(
            "Distance cutoff",
            0.25,
            0.55,
            0.52,
            0.01,
            key="limit",
            help="Lower values reject more faces.",
        )
        st.slider("Cooldown in minutes", 1, 60, 30, key="minutes")
        st.caption("After cooldown, a second mark is still blocked for this lesson today.")
    st.caption("COMP-212L  ·  BS AI Yellow  \nPAF-IAST")

# Leaving the scanner, switching workspaces or changing lessons stops the webcam.
context = (demo, state.lesson, date.today(), page.title)
if state.get("context") != context:
    stop_camera()
    state.pop("camera_error", None)
    state.context = context
# Run only the page selected in the sidebar.
page.run()
