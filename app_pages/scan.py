"""Capture an image or repeatedly process the laptop webcam."""

from datetime import date, datetime

import cv2
import streamlit as st

from core.camera import camera, stop_camera
from core.demo import photos
from core.vision import read_photo, scan

state = st.session_state
book = state.book
lesson = state.lesson
today = date.today()


def results_panel(results):
    with st.card(
        "Scan results",
        icon=":material/document_scanner:",
        caption=f"Distance cutoff  ·  {state.limit:.2f}",
    ):
        for result in results:
            color = "green" if result.status == "Recorded" else "blue"
            if result.status == "Unknown":
                color = "orange"
            with st.container(horizontal=True, vertical_alignment="center"):
                st.markdown(f"**{result.name if result.name != 'Unknown' else 'No match'}**")
                st.badge(result.status, color=color)
            if result.distance is not None:
                st.caption(f"Nearest distance   ·   {result.distance:.3f}")
        if not results:
            st.caption("No faces found yet. Face the camera and move closer.")
        count = book.records(today.isoformat(), lesson).Status.eq("Present").sum()
        st.divider(gap="small")
        st.markdown(f"**{count} present** in this lesson")


# While the camera runs, refresh just this part of the screen every 0.4 seconds.
@st.fragment(run_every=0.4)
def live_feed():
    if not state.running:
        return
    if today != date.today():
        stop_camera()
        st.rerun()
    ok, frame = camera().read()
    if not ok:
        stop_camera()
        state.camera_error = True
        st.rerun()
    # OpenCV reads blue first. The face model expects red first.
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    frame, results = scan(rgb, book, lesson, state.limit, state.minutes, live=True)
    left, right = st.columns([1.85, 1])
    left.image(
        frame,
        alt="Current webcam frame. Each detected face is labelled in scan results.",
        width="stretch",
    )
    with right:
        results_panel(results)


st.title("Take attendance", anchor=False)
st.caption(f"{lesson}   ·   {today:%d %B %Y}   ·   One entry per student, lesson and date")
roster = book.students()
if roster.empty:
    st.info("Add students before opening today's lesson.")
    st.page_link("app_pages/students.py", label="Add a student", icon=":material/person_add:")
    st.stop()

rows = book.records(today.isoformat(), lesson)
if rows.empty:
    st.write(f"Open this lesson to include all {len(roster)} students on the roster.")
    if st.button("Open lesson", type="primary", key="open"):
        book.open_lesson(lesson, today)
        st.rerun()
    st.stop()
if len(rows) < len(roster):
    # Include students added after the instructor opened today's lesson.
    book.open_lesson(lesson, today)
    rows = book.records(today.isoformat(), lesson)

modes = ["Live camera", "Snapshot", "Upload", "Manual"]
if state.demo:
    modes.insert(0, "Sample group")
mode = st.segmented_control(
    "Input",
    modes,
    default=modes[0],
    required=True,
    key=f"mode_{state.demo}",
    label_visibility="collapsed",
    on_change=stop_camera,
    size="large",
)
if mode == "Manual":
    with st.card("Review today's register", icon=":material/fact_check:"):
        choice = st.selectbox(
            "Student",
            rows.Roll,
            key=f"manual_student_{state.demo}_{lesson}",
            format_func=lambda r: f"{r} · {rows.loc[rows.Roll == r, 'Student'].iloc[0]}",
        )
        row = rows[rows.Roll == choice].iloc[0]
        if row.Status == "Present":
            st.write(f"Present at {row.Time} · {row.Method}")
            if st.button(
                "Undo check-in",
                disabled=not st.checkbox(
                    "Return this student to waiting", key=f"undo_{state.demo}_{lesson}_{choice}"
                ),
            ):
                book.undo(choice, lesson, today)
                st.rerun()
        elif st.button("Mark present", type="primary", key="manual"):
            book.mark(choice, lesson, datetime.now())
            st.rerun()
        st.dataframe(
            rows[["Roll", "Student", "Status", "Time", "Method"]],
            hide_index=True,
            alt="Check-in status for every student in this lesson",
        )
elif not book.faces():
    st.info("No face profiles yet. Enroll a portrait in Students or use Manual.")
elif mode == "Live camera":
    st.caption(
        "Uses the webcam on the computer running Rollmark. Start only with everyone's permission."
    )
    if state.pop("camera_error", False):
        st.error("Camera unavailable. Check camera permission, close other video apps or try Snapshot.")
    if state.running:
        st.button("Stop camera", icon=":material/stop_circle:", on_click=stop_camera, type="primary")
        live_feed()
    elif st.button("Start camera", icon=":material/videocam:", type="primary"):
        state.running = True
        st.rerun()
else:
    left, right = st.columns([1.85, 1])
    with left:
        if mode == "Sample group":
            rgb = photos()[2]
        else:
            file = (
                st.camera_input("Take a photo", key=f"snap_{state.demo}")
                if mode == "Snapshot"
                else st.file_uploader(
                    "Choose a group photo",
                    type=["jpg", "jpeg", "png"],
                    max_upload_size=12,
                    key=f"group_{state.demo}",
                )
            )
            if not file:
                st.stop()
            try:
                rgb = read_photo(file)
            except ValueError as error:
                st.error(str(error))
                st.stop()
        slot = st.empty()
        label = "Scan group" if mode == "Sample group" else "Scan photo"
        clicked = st.button(
            label, key="scan", icon=":material/center_focus_strong:", type="primary", width="stretch"
        )
    with right:
        if clicked:
            # The sample, snapshot and upload all use the same recognition and attendance rules.
            image, results = scan(rgb, book, lesson, state.limit, state.minutes)
            slot.image(
                image,
                width="stretch",
                alt="Scanned group with name labels. Outcomes are listed in scan results.",
            )
            results_panel(results)
        else:
            slot.image(rgb, width="stretch", alt="Group photograph ready to scan")
            with st.card("Ready to scan", icon=":material/center_focus_strong:"):
                st.write(
                    "A match checks the student in immediately. Unknown faces stay out of the register."
                )
                if mode == "Sample group":
                    st.caption("Two students have portraits on file. The third person is a visitor.")
    if mode == "Sample group":
        st.caption(
            "Try a second scan to see duplicate protection. Reset demo in the sidebar to start again."
        )
