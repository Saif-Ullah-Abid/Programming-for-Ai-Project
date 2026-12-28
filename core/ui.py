"""Shared display helpers. Keep the attendance calculations in core/reports.py."""

import streamlit as st

from core.register import ROOT
from core.reports import daily


def banner(present, total):
    # Replace the placeholders in the dashboard graphic with today's counts.
    rate = round(present * 100 / total) if total else 0
    svg = (ROOT / "assets/summary.svg").read_text()
    numbers = {"rate": rate, "present": present, "waiting": total - present, "total": total}
    for key, value in numbers.items():
        svg = svg.replace("{{" + key + "}}", str(value))
    st.image(
        svg,
        width="stretch",
        alt=f"{present} of {total} present, {total - present} waiting, {rate}% attendance.",
    )


def trend(rows):
    # Show the ten most recent class dates with short month-day labels.
    days = daily(rows).tail(10).copy()
    days["Date"] = days.Date.str.slice(5)
    st.echarts_chart(
        {
            "dataset": {"source": days},
            "grid": {"left": 32, "right": 18, "top": 24, "bottom": 32},
            "xAxis": {"type": "category", "axisTick": {"show": False}},
            "yAxis": {"type": "value", "minInterval": 1},
            "tooltip": {"trigger": "axis"},
            "series": [
                {
                    "type": "bar",
                    "barMaxWidth": 34,
                    "showBackground": True,
                    "backgroundStyle": {"color": "#f2f4fb"},
                    "label": {"show": True, "position": "top"},
                    "encode": {"x": "Date", "y": "Present", "tooltip": ["Present", "Seats"]},
                }
            ],
        },
        height=225,
        alt=f"Up to ten class dates. The latest has {days.Present.iloc[-1]} check-ins.",
    )


def table(rows):
    st.dataframe(
        rows,
        hide_index=True,
        placeholder="—",
        alt="Attendance by date, lesson, student and check-in method",
        column_config={"Distance": st.column_config.NumberColumn(format="%.3f")},
    )
