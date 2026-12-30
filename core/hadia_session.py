"""Controls for one lesson on this computer's local date."""

from datetime import date, datetime, timedelta

import streamlit as st

from core.hadia_register import Window
from core.saif_camera import live_preview, stop_camera


def arrivals(rows):
    checked = rows[rows.Status.isin(["Present", "Late"])]
    late = int(checked.Status.eq("Late").sum())
    with st.card("Arrival log", icon=":material/how_to_reg:", caption="Newest check-ins first"):
        st.progress(
            len(checked) / len(rows) if len(rows) else 0,
            text=f"{len(checked)} of {len(rows)} checked in   ·   {late} late",
        )
        if checked.empty:
            st.caption("Names and check-in times will appear here.")
        else:
            st.dataframe(
                checked[["Student", "Time", "Status"]],
                hide_index=True,
                height=276,
                alt="Checked-in students with first arrival time and on-time or late status",
            )


def heading(window, now):
    phase = window.phase(now) if window else "Open"
    color = "blue" if phase == "Scheduled" else "green"
    if phase in ("Late", "Closed"):
        color = "orange" if phase == "Late" else "gray"
    with st.container(horizontal=True, vertical_alignment="center"):
        st.badge(phase, color=color, icon=":material/schedule:")
        if window:
            st.caption(
                f"Opens {window.opens}   ·   Late from {window.late}   ·   Closes {window.closes}"
            )
        else:
            st.caption("Open until stopped  ·  No late cutoff")
        st.space("stretch")
        st.caption(now.strftime("%H:%M:%S"))


@st.fragment(run_every=1)
def monitor():
    state = st.session_state
    now = datetime.now()
    window = state.book.window(state.lesson, now.date())
    phase = window.phase(now) if window else "Open"
    if not state.running or now.date() != state.context[2] or phase == "Closed":
        stop_camera()
        st.rerun()
    heading(window, now)
    left, right = st.columns([1.65, 1])
    with left:
        if phase == "Scheduled":
            st.info(
                f"Camera will start at {window.opens}. Keep this page open and allow camera access when prompted."
            )
        else:
            live_preview(window)
            faces = state.get("overlay", {}).get("faces", [])
            if faces:
                with st.container(horizontal=True):
                    for face in faces:
                        color = "orange" if face["status"] in ("Unknown", "Late") else "green"
                        message = (
                            "Visitor · Unknown"
                            if face["status"] == "Unknown"
                            else f"{face['name']} · {face['status']}"
                        )
                        st.badge(message, color=color)
            else:
                st.caption("Face the camera in good light. Each student checks in once.")
            st.caption(f"{state.checks} frames checked   ·   First check-in time is preserved")
    with right:
        arrivals(state.book.records(now.date().isoformat(), state.lesson))


def run_session(rows):
    state = st.session_state
    book, lesson = state.book, state.lesson
    today = date.today()
    window = book.window(lesson, today)
    if state.running:
        st.button("Stop camera", icon=":material/stop_circle:", on_click=stop_camera, type="primary")
        monitor()
        return

    if state.pop("camera_error", False):
        st.error("Camera unavailable. Allow camera access, close other camera apps and try again.")
    left, right = st.columns([1.65, 1])
    with left, st.card("Automatic attendance", icon=":material/videocam:"):
        st.caption("Start once. Each recognised face checks in automatically. Keep this tab open.")
        if window:
            heading(window, datetime.now())
        timed = st.toggle(
            "Set attendance times", value=bool(window), key=f"timed_{state.demo}_{lesson}_{today}"
        )
        choice = None
        if timed:
            now = datetime.now().replace(second=0, microsecond=0)
            times = (
                [window.opens, window.late, window.closes]
                if window
                else [(now + timedelta(minutes=m)).strftime("%H:%M") for m in (0, 10, 45)]
            )
            fields = st.columns(3)
            selected = []
            for col, title, value in zip(fields, ["Opens", "Late from", "Closes"], times):
                clock = col.time_input(
                    title,
                    datetime.strptime(value, "%H:%M").time(),
                    step=60,
                    required=True,
                    key=f"{state.demo}_{lesson}_{today}_{title}",
                )
                selected.append(clock.strftime("%H:%M") if clock else "")
            try:
                choice = Window(*selected)
            except ValueError:
                st.warning(
                    "Choose three times in order on the same day. Opening must be before the late cutoff and closing."
                )
            st.caption(
                "Local time today. Late arrivals count as attended. Closing blocks new check-ins for this lesson."
            )
        elif window:
            st.caption(
                "Starting without times clears this lesson’s schedule. Saved arrivals stay unchanged."
            )
        else:
            st.caption("Untimed session · Use Stop camera to finish.")
        closed = choice and choice.phase(datetime.now()) == "Closed"
        if closed:
            st.warning("This session has closed. Set a later closing time or choose another lesson.")
        scheduled = choice and choice.phase(datetime.now()) == "Scheduled"
        if st.button(
            "Schedule camera" if scheduled else "Start camera",
            key="start",
            type="primary",
            icon=":material/play_arrow:",
            width="stretch",
            disabled=bool(timed and (not choice or closed)),
        ):
            book.set_window(lesson, today, choice)
            state.running = True
            state.checks = 0
            st.rerun()
        st.caption("Use the camera with permission. Frames are processed locally and discarded.")
    with right:
        arrivals(rows)
