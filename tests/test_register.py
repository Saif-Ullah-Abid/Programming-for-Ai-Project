import unittest
from datetime import datetime, timedelta
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import pandas as pd
from openpyxl import load_workbook

from core.hadia_register import Register, Student
from core.izaz_reports import csv_bytes, summary, workbook


class RegisterTests(unittest.TestCase):
    def setUp(self):
        self.book = Register()
        self.addCleanup(self.book.db.close)
        self.book.add(Student(" a1 ", "Ali"))
        self.now = datetime.now().replace(hour=10, minute=0, second=0)
        self.day = self.now.date()
        self.book.open_lesson("Lab", self.day)

    def test_validation(self):
        self.assertEqual(self.book.students().roll.iloc[0], "A1")
        for roll in ["", "../photo", "A 2"]:
            with self.assertRaises(ValueError):
                Student(roll, "Zara")
        with self.assertRaises(ValueError):
            self.book.add(Student("A1", "Different name"))
        for vector in [np.zeros(127), np.full(128, np.nan)]:
            with self.assertRaises(ValueError):
                self.book.add(Student("A2", "Zara"), vector)

    def test_cooldown_and_repeat_after_expiry(self):
        self.assertEqual(self.book.mark("A1", "Lab", self.now), "Recorded")
        self.assertEqual(self.book.mark("A1", "LAB", self.now), "Cooldown")
        later = self.now + timedelta(minutes=30)
        self.assertEqual(self.book.mark("A1", "Lab", later), "Already present")
        self.assertEqual(list(self.book.records().Time), ["10:00:00"])

    def test_different_lessons_same_day(self):
        self.book.open_lesson("Theory", self.day)
        self.book.mark("A1", "Lab", self.now)
        self.assertEqual(summary(self.book.records()).Rate.iloc[0], 50)
        self.assertEqual(self.book.mark("A1", "Theory", self.now), "Recorded")
        self.assertEqual(summary(self.book.records()).Rate.iloc[0], 100)

    def test_unmarked_and_late_enrollment(self):
        old = self.day - timedelta(days=40)
        self.book.open_lesson("Lab", old)
        self.book.add(Student("A2", "Mina"))
        self.book.open_lesson("Lab", self.day)
        self.assertEqual(list(self.book.records(old.isoformat()).Status), ["Absent"])
        self.assertEqual(
            list(self.book.records(self.day.strftime("%Y-%m")).Status), ["Waiting", "Waiting"]
        )

    def test_undo_and_remove(self):
        self.book.mark("A1", "Lab", self.now)
        self.book.undo("A1", "Lab", self.day)
        self.assertEqual(self.book.records().Status.iloc[0], "Waiting")
        self.book.remove("A1")
        self.assertTrue(self.book.records().empty)

    def test_second_connection_cannot_overwrite_first(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "test.sqlite"
            first, other = Register(path), Register(path)
            first.add(Student("A", "Zoya"))
            first.open_lesson("Lab", self.day)
            first.mark("A", "Lab", self.now, 0.32)
            first.db.close()
            self.assertEqual(other.mark("A", "Lab", self.now), "Cooldown")
            self.assertEqual(other.records().Distance.iloc[0], 0.32)
            other.db.close()

    def test_export_round_trip(self):
        self.book.mark("A1", "Lab", self.now, 0.25)
        self.book.open_lesson("=1+2", self.day)
        rows = self.book.records()
        csv = pd.read_csv(BytesIO(csv_bytes(rows)))
        report = load_workbook(BytesIO(workbook(rows)))
        self.assertEqual(report.sheetnames, ["Register", "By student", "By day"])
        self.assertEqual(report["Register"].max_row, len(csv) + 1)
        self.assertEqual(report["By student"]["E2"].value, 50)
        self.assertEqual(csv.Lesson.iloc[1], "'=1+2")
        self.assertNotIn("vector", csv.columns)
        self.assertEqual(report["Register"]["B3"].data_type, "s")

    def test_remove_vector_keeps_attendance(self):
        self.book.add(Student("A1", "Ali"), np.ones(128), replace=True)
        self.book.mark("A1", "Lab", self.now, 0.34)
        self.book.forget_face("A1")
        self.assertFalse(self.book.faces())
        self.assertEqual(self.book.records().Status.iloc[0], "Present")
