"""Shared display helpers. Keep the attendance calculations in core/izaz_reports.py."""

import streamlit as st

from core.hadia_register import ROOT
from core.izaz_reports import daily


def banner(present, total, closed=False):
    # Replace the placeholders in the dashboard graphic with today's counts.
    rate = round(present * 100 / total) if total else 0
    svg = (ROOT / "assets/summary.svg").read_text()
    if closed:
        svg = svg.replace("WAITING", "ABSENT")
    numbers = {"rate": rate, "present": present, "waiting": total - present, "total": total}
    for key, value in numbers.items():
        svg = svg.replace("{{" + key + "}}", str(value))
    st.image(
        svg,
        width="stretch",
        alt=f"{present} of {total} present, {total - present} without a check-in, {rate}% attendance.",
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


def page_title(title, file, steps):
    """Show the current screen's source file and the actual functions behind it."""
    from inspect import getsourcefile, getsourcelines
    from pathlib import Path
    from textwrap import dedent

    with st.container(horizontal=True, vertical_alignment="center"):
        st.title(title, anchor=False)
        with st.popover("How it works", icon=":material/code:", width="content"):
            st.caption(f"Page · app_pages/{Path(file).name}")
            for explain, function in steps:
                lines, number = getsourcelines(function)
                module = Path(getsourcefile(function) or file).name
                st.markdown(f"**{function.__name__}** · `core/{module}` · line {number}")
                st.write(explain)
                with st.expander(f"View {function.__name__}()"):
                    st.code(dedent("".join(lines)), language="python", wrap_lines=True)
