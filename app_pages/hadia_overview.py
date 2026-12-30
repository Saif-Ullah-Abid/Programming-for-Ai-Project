from datetime import date, datetime

import streamlit as st

from core.hadia_register import Register
from core.hadia_ui import banner, page_title, trend
from core.izaz_reports import daily

state = st.session_state
book = state.book
today = date.today()
roster = book.students()
# The chart uses the full lesson history. The counters use just today's rows.
history = book.records(lesson=state.lesson)
rows = history[history.Date == today.isoformat()]
present = rows[rows.Status.isin(["Present", "Late"])]
window = book.window(state.lesson, today)
closed = window and window.phase(datetime.now()) == "Closed"

with st.container(horizontal=True, vertical_alignment="center"):
    page_title(
        "Today's register",
        __file__,
        [
            (
                "The app reads one row for each eligible student and lesson. Today’s date selects the current list.",
                Register.records,
            ),
            (
                "The chart groups the register by date and counts check-ins, including late arrivals.",
                daily,
            ),
        ],
    )
    if st.button("Take attendance", type="primary", icon=":material/center_focus_strong:", key="take"):
        st.switch_page("app_pages/saif_scan.py")
st.caption(
    f"{today:%A, %d %B %Y}   ·   {state.lesson}   ·   {'Demo class' if state.demo else 'Classroom'}"
)
banner(len(present), len(roster), closed)
if window:
    st.caption(
        f"{window.phase(datetime.now())}  ·  {window.opens} – {window.closes}  ·  Late from {window.late}  ·  {present.Status.eq('Late').sum()} late arrivals"
    )

if roster.empty:
    st.info("Add the first student to start your class register.")
    st.page_link("app_pages/hadia_students.py", label="Register a student", icon=":material/person_add:")
    st.stop()

left, right = st.columns([1.65, 1])
with left.card(
    "Attendance by date", icon=":material/bar_chart:", caption="Last 10 class dates  ·  students present"
):
    if history.empty:
        st.caption("Open this lesson to start its history.")
    else:
        trend(history)
with right.card("Recent arrivals", icon=":material/schedule:", caption="Today  ·  newest first"):
    for row in present.head(5).itertuples():
        with st.container(horizontal=True, vertical_alignment="center"):
            st.markdown(f":green[:material/check_circle:]  **{row.Student}**", width="stretch")
            if row.Status == "Late":
                st.badge("Late", color="orange")
            st.caption(row.Time)
    if present.empty:
        st.caption("Check-ins will appear here as students arrive.")

# The ~ reverses the test, keeping students whose rolls are missing from today's check-ins.
waiting = roster[~roster.roll.isin(present.Roll)]
label = "Absent" if closed else "Waiting for check-in"
with st.card(f"{label}   ·   {len(waiting)}", icon=":material/group:"):
    if waiting.empty:
        st.success("Everyone is present.")
    else:
        with st.container(horizontal=True, gap="small"):
            for row in waiting.itertuples():
                st.badge(f"{row.name}   ·   {row.roll}", color="blue")
