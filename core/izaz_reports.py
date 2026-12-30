"""The table, CSV and workbook all use the same filtered rows."""

from io import BytesIO

import numpy as np
import pandas as pd
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter


def count_arrivals(rows):
    # Convert each attendance status to a 1 or a 0. Late students still attended.
    return rows.assign(
        Present=rows.Status.isin(["Present", "Late"]).astype(int),
        Late=rows.Status.eq("Late").astype(int),
    )


def summary(rows):
    totals = count_arrivals(rows)
    # For each student, sum adds the 1s and size counts all eligible lessons.
    result = totals.groupby(["Roll", "Student"], as_index=False).agg(
        Present=("Present", "sum"), Lessons=("Lesson", "size"), Late=("Late", "sum")
    )
    result["Rate"] = (100 * result.Present / result.Lessons).round(1)
    return result[["Roll", "Student", "Present", "Lessons", "Rate", "Late"]].sort_values(
        ["Rate", "Roll"]
    )


def daily(rows):
    # Group the same records by date for the chart and the By day sheet.
    return (
        count_arrivals(rows)
        .groupby("Date", as_index=False)
        .agg(Present=("Present", "sum"), Seats=("Roll", "size"), Late=("Late", "sum"))
    )


def safe_cells(rows):
    # Excel can interpret user text as a formula, even in a CSV.
    clean = rows.copy()
    for column in ["Student", "Lesson", "Roll", "Section"]:
        if column in clean:
            clean[column] = clean[column].map(
                lambda s: "'" + s if s.lstrip().startswith(("=", "+", "-", "@")) else s
            )
    return clean


def csv_bytes(rows):
    return safe_cells(rows).to_csv(index=False).encode("utf-8-sig")


def workbook(rows):
    # Build the three sheets in memory so the browser can download one Excel file.
    file = BytesIO()
    with pd.ExcelWriter(file, engine="openpyxl") as writer:
        for title, data in [("Register", rows), ("By student", summary(rows)), ("By day", daily(rows))]:
            safe_cells(data).to_excel(writer, index=False, sheet_name=title)
            sheet = writer.sheets[title]
            sheet.freeze_panes = "A2"
            sheet.auto_filter.ref = sheet.dimensions
            for index, cell in enumerate(sheet[1], 1):
                cell.fill = PatternFill("solid", fgColor="172853")
                cell.font = Font(bold=True, color="FFFFFF")
                sheet.column_dimensions[get_column_letter(index)].width = 24
                if cell.value in ("Rate", "Distance"):
                    for value in sheet[get_column_letter(index)][1:]:
                        value.number_format = '0.0"%"' if cell.value == "Rate" else "0.0000"
    return file.getvalue()


def distance_plot(values):
    """Show the spread of accepted distances only."""
    from matplotlib.figure import Figure
    from matplotlib.ticker import MaxNLocator

    figure = Figure(figsize=(7, 2.1), layout="constrained")
    axis = figure.subplots()
    axis.hist(values, bins=list(np.linspace(0, 0.6, 13)), color="#4659dc", rwidth=0.82)
    axis.set(xlabel="Distance", ylabel="Check-ins")
    axis.spines[["top", "right"]].set_visible(False)
    axis.yaxis.set_major_locator(MaxNLocator(integer=True))
    return figure
