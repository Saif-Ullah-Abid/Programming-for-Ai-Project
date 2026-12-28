from datetime import date

import streamlit as st

from core.ui import banner, trend

state = st.session_state
book = state.book
today = date.today()
roster = book.students()
# The chart uses the full lesson history. The counters use just today's rows.
history = book.records(lesson=state.lesson)
rows = history[history.Date == today.isoformat()]
present = rows[rows.Status == "Present"]

with st.container(horizontal=True, vertical_alignment="center"):
    st.title("Today's register", anchor=False)
    if st.button("Take attendance", type="primary", icon=":material/center_focus_strong:", key="take"):
        st.switch_page("app_pages/scan.py")
st.caption(
    f"{today:%A, %d %B %Y}   ·   {state.lesson}   ·   {'Demo class' if state.demo else 'Classroom'}"
)
banner(len(present), len(roster))

if roster.empty:
    st.info("Add the first student to start your class register.")
    st.page_link("app_pages/students.py", label="Register a student", icon=":material/person_add:")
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
            st.caption(row.Time)
    if present.empty:
        st.caption("Check-ins will appear here as students arrive.")

# The ~ reverses the test, keeping students whose rolls are missing from today's check-ins.
waiting = roster[~roster.roll.isin(present.Roll)]
with st.card(f"Waiting for check-in   ·   {len(waiting)}", icon=":material/group:"):
    if waiting.empty:
        st.success("Everyone is present.")
    else:
        with st.container(horizontal=True, gap="small"):
            for row in waiting.itertuples():
                st.badge(f"{row.name}   ·   {row.roll}", color="blue")
