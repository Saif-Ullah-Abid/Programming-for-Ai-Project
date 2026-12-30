"""Capture an image or repeatedly process the laptop webcam."""

from datetime import date, datetime

import streamlit as st

from core.hadia_register import Register, Window
from core.hadia_session import heading, run_session
from core.hadia_ui import page_title
from core.izaz_demo import photos
from core.saif_camera import process_frame, stop_camera
from core.saif_vision import read_photo, scan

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
            if result.status in ("Unknown", "Late", "Closed", "Scheduled"):
                color = "orange"
            with st.container(horizontal=True, vertical_alignment="center"):
                st.markdown(f"**{result.name if result.name != 'Unknown' else 'No match'}**")
                st.badge(result.status, color=color)
            if result.distance is not None:
                st.caption(f"Nearest distance   ·   {result.distance:.3f}")
        if not results:
            st.caption("No faces found yet. Face the camera and move closer.")
        count = book.records(today.isoformat(), lesson).Status.isin(["Present", "Late"]).sum()
        st.divider(gap="small")
        st.markdown(f"**{count} present** in this lesson")


page_title(
    "Take attendance",
    __file__,
    [
        (
            "The browser sends one small frame. OpenCV reads the colours and passes it to the scanner.",
            process_frame,
        ),
        (
            "Each detected face is compared with the enrolled portraits. Unknown faces stay off the register.",
            scan,
        ),
        (
            "The laptop clock decides whether a check-in is on time, late or outside the session.",
            Window.phase,
        ),
        (
            "Only the first match for this student, date and lesson can fill the empty check-in time.",
            Register.mark,
        ),
    ],
)
st.caption(f"{lesson}   ·   {today:%d %B %Y}   ·   One entry per student, lesson and date")
roster = book.students()
if roster.empty:
    st.info("Add students before opening today's lesson.")
    st.page_link("app_pages/hadia_students.py", label="Add a student", icon=":material/person_add:")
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
window = book.window(lesson, today)
if window and mode != "Live camera":
    heading(window, datetime.now())
    if window.phase(datetime.now()) in ("Scheduled", "Closed"):
        st.info("Check-ins are outside the saved hours. Use Live camera to review the schedule.")
        st.stop()

if mode == "Manual":
    with st.card("Review today's register", icon=":material/fact_check:"):
        choice = st.selectbox(
            "Student",
            rows.Roll,
            key=f"manual_student_{state.demo}_{lesson}",
            format_func=lambda r: f"{r} · {rows.loc[rows.Roll == r, 'Student'].iloc[0]}",
        )
        row = rows[rows.Roll == choice].iloc[0]
        if row.Status in ("Present", "Late"):
            st.write(f"{row.Status} at {row.Time} · {row.Method}")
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
    run_session(rows)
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
