"""One register per class date and lesson, stored in SQLite."""

import json
import re
import sqlite3
import weakref
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_LESSON = "COMP-212L Lab"


@dataclass
class Student:
    # Python builds the constructor from these four fields.
    roll: str
    name: str
    section: str = "BS AI - Yellow"
    email: str = ""

    def __post_init__(self):
        # This runs automatically after Student(...) so " ai-101 " and "AI-101" share one roll.
        self.roll = self.roll.strip().upper()
        self.name = " ".join(self.name.split())
        self.section = self.section.strip()
        self.email = self.email.strip()
        if not re.fullmatch(r"[A-Z0-9][A-Z0-9_-]{0,29}", self.roll):
            raise ValueError("Use a roll number like AI-105, starting with a letter or digit.")
        if not self.name or not self.name[0].isalpha() or not self.section:
            raise ValueError("Enter a name starting with a letter and a section.")
        if self.email and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", self.email):
            raise ValueError("Check the email address or leave it empty.")


class Register:
    def __init__(self, path=":memory:"):
        # Streamlit can rerun the same browser session on a different thread.
        self.db = sqlite3.connect(path, check_same_thread=False)
        # Close the database when the browser session lets go of its register.
        weakref.finalize(self, self.db.close)
        # Each student has one profile and can have many attendance rows, one per lesson and day.
        self.db.executescript("""
            PRAGMA foreign_keys = ON;
            CREATE TABLE IF NOT EXISTS students (
                roll TEXT PRIMARY KEY, name TEXT, section TEXT, email TEXT, vector TEXT
            );
            CREATE TABLE IF NOT EXISTS attendance (
                day TEXT, lesson TEXT COLLATE NOCASE, roll TEXT REFERENCES students(roll)
                ON DELETE CASCADE, marked_at TEXT, source TEXT, distance REAL,
                PRIMARY KEY (day, lesson, roll)
            );
        """)

    def add(self, student: Student, vector=None, *, replace=False):
        encoded = None
        if vector is not None:
            vector = np.asarray(vector, dtype=float)
            if vector.shape != (128,) or not np.isfinite(vector).all():
                raise ValueError("A face needs 128 finite values.")
            # SQLite stores the numbers as JSON text. faces() converts them back into a list.
            encoded = json.dumps(vector.tolist())
        values = (student.name, student.section, student.email, encoded, student.roll)
        with self.db:
            if replace:
                # COALESCE keeps the old vector when only the student's details change.
                self.db.execute(
                    """
                    UPDATE students SET name=?, section=?, email=?, vector=COALESCE(?,vector)
                    WHERE roll=?""",
                    values,
                )
            else:
                try:
                    self.db.execute(
                        "INSERT INTO students(name,section,email,vector,roll) VALUES(?,?,?,?,?)", values
                    )
                except sqlite3.IntegrityError as error:
                    raise ValueError(
                        "That roll number is already registered. Choose Edit to update it."
                    ) from error

    def forget_face(self, roll):
        with self.db:
            self.db.execute("UPDATE students SET vector=NULL WHERE roll=?", (roll,))

    def remove(self, roll):
        with self.db:
            self.db.execute("DELETE FROM students WHERE roll=?", (roll,))

    def students(self):
        return pd.read_sql_query(
            """
            SELECT roll, name, section, email,
            CASE WHEN vector IS NULL THEN 'Manual' ELSE 'Enrolled' END AS face
            FROM students ORDER BY roll""",
            self.db,
        )

    def faces(self):
        rows = self.db.execute(
            "SELECT roll, name, vector FROM students WHERE vector IS NOT NULL ORDER BY roll"
        )
        return [(roll, name, json.loads(vector)) for roll, name, vector in rows]

    def open_lesson(self, lesson, day):
        # Start everyone with an empty check-in time. Reopening adds only missing rolls.
        with self.db:
            self.db.execute(
                """
                INSERT OR IGNORE INTO attendance(day, lesson, roll)
                SELECT ?, ?, roll FROM students""",
                (day.isoformat(), lesson),
            )

    def mark(self, roll, lesson, now, distance=None, cooldown=30):
        # A manual check-in has no face distance. A face match can have distance zero.
        day = now.date().isoformat()
        source = "Manual" if distance is None else "Face"
        with self.db:
            # Only a row with an empty time can change. Repeated scans keep the first time.
            saved = self.db.execute(
                """
                UPDATE attendance SET marked_at=?, source=?, distance=?
                WHERE day=? AND lesson=? AND roll=? AND marked_at IS NULL""",
                (now.isoformat(timespec="seconds"), source, distance, day, lesson, roll),
            )
            if saved.rowcount:
                return "Recorded"
            # No row changed. Read the first time to explain why the check-in was skipped.
            row = self.db.execute(
                "SELECT marked_at FROM attendance WHERE day=? AND lesson=? AND roll=?",
                (day, lesson, roll),
            ).fetchone()
            if not row or not row[0]:
                return "Open lesson first"
            # The cooldown changes the message. A second mark is still blocked after it ends.
            minutes = (now - datetime.fromisoformat(row[0])).total_seconds() / 60
            return "Cooldown" if minutes < cooldown else "Already present"

    def undo(self, roll, lesson, day):
        with self.db:
            self.db.execute(
                """
                UPDATE attendance SET marked_at=NULL, source=NULL, distance=NULL
                WHERE day=? AND lesson=? AND roll=?""",
                (day.isoformat(), lesson, roll),
            )

    def records(self, period="", lesson=None):
        """Pass YYYY-MM-DD for one day, YYYY-MM for a month, or leave it empty."""
        # An empty check-in remains Waiting today and becomes Absent on a later day.
        return pd.read_sql_query(
            """
            SELECT day AS Date, lesson AS Lesson, roll AS Roll, name AS Student,
                   section AS Section,
                   CASE WHEN marked_at IS NOT NULL THEN 'Present'
                        WHEN day < ? THEN 'Absent' ELSE 'Waiting' END AS Status,
                   substr(marked_at,12) AS Time, source AS Method, distance AS Distance
            FROM attendance JOIN students USING(roll)
            WHERE day LIKE ? AND (? IS NULL OR lesson=?)
            ORDER BY day DESC, marked_at DESC, roll""",
            self.db,
            params=[date.today().isoformat(), period + "%", lesson, lesson],
        )


def classroom():
    folder = ROOT / "data"
    folder.mkdir(exist_ok=True)
    return Register(folder / "classroom.sqlite")
