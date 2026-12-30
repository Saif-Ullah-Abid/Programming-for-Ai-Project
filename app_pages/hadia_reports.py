# This page filters and displays records. core/izaz_reports.py calculates totals and builds files.
from datetime import date

import numpy as np
import streamlit as st

from core.hadia_register import Register
from core.hadia_ui import page_title, table, trend
from core.izaz_reports import count_arrivals, csv_bytes, distance_plot, summary, workbook

state = st.session_state
book = state.book
page_title(
    "Reports",
    __file__,
    [
        (
            "On-time and late arrivals each add one check-in. Only a late arrival also adds one to Late.",
            count_arrivals,
        ),
        (
            "The selected date or month filters SQLite rows. An empty check-in becomes absent when the session closes.",
            Register.records,
        ),
        (
            "Pandas counts each student’s attended lessons, including late arrivals, then divides by eligible lessons.",
            summary,
        ),
        ("One filtered register supplies the CSV file.", csv_bytes),
        ("The workbook adds one sheet per summary and freezes the header row.", workbook),
    ],
)
st.caption("Review attendance records and export the filtered register.")
with st.container(horizontal=True, vertical_alignment="bottom"):
    period = st.segmented_control(
        "Period", ["Day", "Month", "All"], required=True, default="Day", key="period", size="large"
    )
    # SQLite dates start with YYYY-MM-DD. Use YYYY-MM for a month or an empty string for all.
    prefix = ""
    if period == "Day":
        day = st.date_input("Class date", value=date.today(), width=180)
        prefix = day.isoformat()
    elif period == "Month":
        months = sorted(
            {day[:7] for day in book.records().Date} | {date.today().strftime("%Y-%m")}, reverse=True
        )
        prefix = st.selectbox("Month", months, width=150)
    # Start with the chosen dates, then narrow the rows by lesson and roll number.
    rows = book.records(prefix)
    lesson = st.selectbox(
        "Lesson", sorted(rows.Lesson.unique()), index=None, placeholder="All lessons", width=220
    )
    if lesson is not None:
        rows = rows[rows.Lesson == lesson]
    names = dict(zip(rows.Roll, rows.Student))
    roll = st.selectbox(
        "Student",
        list(names),
        index=None,
        format_func=lambda r: f"{names[r]} · {r}",
        placeholder="All students",
        width=235,
    )
    if roll is not None:
        rows = rows[rows.Roll == roll]
if rows.empty:
    st.info("No attendance records for this selection. Try another date or choose All.")
    st.stop()

# The table, percentages and downloads all use these same filtered rows.
totals = summary(rows)
present = int(rows.Status.isin(["Present", "Late"]).sum())
with st.grid(5, min_column_width=156):
    st.metric(
        "Lessons",
        len(rows[["Date", "Lesson"]].drop_duplicates()),
        icon=":material/calendar_month:",
        border=True,
    )
    st.metric("Check-ins", present, icon=":material/check_circle:", border=True)
    st.metric("Waiting", int(rows.Status.eq("Waiting").sum()), icon=":material/schedule:", border=True)
    st.metric("Attendance", f"{present / len(rows):.1%}", icon=":material/query_stats:", border=True)

    st.metric(
        "Late arrivals", int(rows.Status.eq("Late").sum()), icon=":material/more_time:", border=True
    )
with st.container(horizontal=True, vertical_alignment="center"):
    view = st.segmented_control(
        "View",
        ["Register", "By student", "Trends"],
        default="Register",
        required=True,
        label_visibility="collapsed",
        key="view",
    )
    filename = ("demo" if state.demo else "class") + "-" + (prefix or "all")
    st.download_button(
        "CSV",
        csv_bytes(rows),
        filename + ".csv",
        "text/csv",
        icon=":material/download:",
        on_click="ignore",
    )
    st.download_button(
        "Excel workbook",
        workbook(rows),
        filename + ".xlsx",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        icon=":material/download:",
        type="primary",
        on_click="ignore",
    )

if view == "Register":
    table(rows)
elif view == "By student":
    st.dataframe(
        totals,
        hide_index=True,
        column_config={
            "Rate": st.column_config.ProgressColumn(
                "Attendance", format="%.1f%%", min_value=0, max_value=100
            )
        },
        alt="Students ordered from lowest to highest attendance",
    )
    st.caption(f"{(totals.Rate < 75).sum()} students below the 75% review line.")
else:
    with st.card("Check-ins by date", icon=":material/bar_chart:"):
        trend(rows)
    # Manual and unmarked rows have no distance, so leave them out of the face statistics.
    values = rows.Distance.dropna().to_numpy(dtype=float)
    if values.size:
        with st.card("Accepted face matches", icon=":material/insights:"):
            st.caption(
                f"Mean distance {np.mean(values):.3f}   ·   Standard deviation {np.std(values):.3f}   ·   Range {values.min():.3f} to {values.max():.3f}"
            )
            st.pyplot(
                distance_plot(values),
                alt="Distribution of distances for accepted face checks, excluding manual marks",
            )
    else:
        st.caption("Scan a face to see distance statistics. Manual entries have no distance.")
st.caption(
    "Check-ins include late arrivals. Waiting becomes absent at the closing time or at midnight for untimed lessons."
)
st.caption("CSV contains the filtered register. Excel also includes summaries by student and date.")
