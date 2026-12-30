"""Boundary checks use a fixed date and never wait for the real clock."""

import sqlite3
import unittest
from datetime import datetime, timedelta
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd
from openpyxl import load_workbook

from core.hadia_register import Register, Window
from core.izaz_reports import csv_bytes, daily, summary, workbook
from core.izaz_student import Student


class TimingTests(unittest.TestCase):
    def setUp(self):
        self.book = Register()
        self.addCleanup(self.book.db.close)
        self.start = datetime(2026, 12, 30, 9, 0)
        self.day = self.start.date()
        self.late = self.start + timedelta(minutes=10)
        self.end = self.start + timedelta(minutes=30)
        self.hours = Window("09:00", "09:10", "09:30")
        for roll in ["A", "B", "C"]:
            self.book.add(Student(roll, "Student " + roll))
        self.book.open_lesson("Lab", self.day)
        self.book.set_window("Lab", self.day, self.hours)

    def test_clock_boundaries(self):
        before = self.start - timedelta(seconds=1)
        self.assertEqual(self.book.mark("A", "Lab", before, 0.2), "Scheduled")
        self.assertEqual(self.book.mark("A", "Lab", self.start, 0.2), "Recorded")
        self.assertEqual(self.book.mark("B", "Lab", self.late, 0.2), "Late")
        self.assertEqual(self.book.mark("C", "Lab", self.end, 0.2), "Closed")
        rows = self.book.records(now=self.end).set_index("Roll")
        self.assertEqual(rows.Status.to_dict(), {"A": "Present", "B": "Late", "C": "Absent"})

    def test_duplicate_does_not_make_an_on_time_student_late(self):
        self.book.mark("A", "Lab", self.late - timedelta(seconds=1))
        self.assertEqual(self.book.mark("A", "lab", self.late), "Cooldown")
        row = self.book.records(now=self.late).iloc[0]
        self.assertEqual((row.Status, row.Time), ("Present", "09:09:59"))

    def test_invalid_hours(self):
        for values in [
            ("10:00", "09:45", "11:00"),
            ("09:00", "09:10", "09:10"),
            ("09:00", "25:00", "26:00"),
        ]:
            with self.assertRaises(ValueError):
                Window(*values)

    def test_manual_and_window_scope(self):
        self.assertEqual(self.book.mark("C", "Lab", self.end), "Closed")
        self.book.open_lesson("Theory", self.day)
        self.assertEqual(self.book.mark("C", "Theory", self.end), "Recorded")
        self.assertIsNone(self.book.window("Lab", self.day + timedelta(days=1)))
        self.assertEqual(self.book.mark("B", "LAB", self.late), "Late")
        self.book.undo("B", "Lab", self.day)
        self.assertEqual(
            self.book.records(lesson="Lab", now=self.late).Status.unique().tolist(), ["Waiting"]
        )

    def test_late_is_preserved_when_window_changes(self):
        self.book.mark("B", "Lab", self.late, 0.3)
        self.book.set_window("Lab", self.day, None)
        self.assertEqual(self.book.records(now=self.end).Status.iloc[0], "Late")
        self.assertEqual(self.book.mark("C", "Lab", self.end), "Recorded")

    def test_late_exports_and_rates(self):
        self.book.mark("A", "Lab", self.start)
        self.book.mark("B", "Lab", self.late, 0.3)
        rows = self.book.records(now=self.end)
        self.assertEqual(summary(rows).set_index("Roll").loc["B", "Rate"], 100)
        self.assertEqual(daily(rows).iloc[0][["Present", "Late", "Seats"]].tolist(), [2, 1, 3])
        self.assertEqual(
            pd.read_csv(BytesIO(csv_bytes(rows))).Status.tolist(), ["Late", "Present", "Absent"]
        )
        excel = load_workbook(BytesIO(workbook(rows)))
        self.assertEqual(excel["Register"]["F2"].value, "Late")
        self.assertEqual(excel["By day"]["D2"].value, 1)

    def test_previous_database_upgrades_and_reopens(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "legacy.sqlite"
            db = sqlite3.connect(path)
            db.execute("""CREATE TABLE attendance (day TEXT,lesson TEXT COLLATE NOCASE, roll TEXT,
                       marked_at TEXT, source TEXT, distance REAL, PRIMARY KEY(day,lesson,roll))""")
            db.execute(
                "INSERT INTO attendance VALUES('2026-12-30','Lab','A','2026-12-30T09:03:00','Manual',NULL)"
            )
            db.commit()
            db.close()
            first = Register(path)
            first.add(Student("A", "Student A"))
            first.set_window("Lab", self.day, self.hours)
            first.db.close()
            second = Register(path)
            self.assertEqual(second.window("lab", self.day), self.hours)
            self.assertEqual(second.records().Status.iloc[0], "Present")
            second.db.close()
