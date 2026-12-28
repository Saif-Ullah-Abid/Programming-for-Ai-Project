"""A fictional class. Nothing here reads or writes the classroom database."""

from datetime import date, datetime, time, timedelta
from random import Random

import numpy as np
from PIL import Image, ImageOps

from core.register import DEFAULT_LESSON, ROOT, Register, Student
from core.vision import enroll, read_photo

NAMES = [
    "Haris Malik",
    "Noor Sami",
    "Maha Ali",
    "Umer Riaz",
    "Areeba Khan",
    "Sameer Asif",
    "Zoya Irfan",
    "Daniyal Mir",
    "Anum Shah",
    "Yasir Gill",
    "Laiba Raza",
    "Rohan Aziz",
]


def photos():
    # The top row contains two portraits. The second row is a separate group shot.
    sheet = read_photo(ROOT / "assets/class.png")
    mid = len(sheet) // 2
    group = sheet[mid:]
    visitor = ROOT / "assets/visitor.jpg"
    if visitor.is_file():
        # Show the visitor separately in the right third. Only the two top portraits are enrolled.
        height, width = group.shape[:2]
        panel_width = width // 3
        portrait = Image.fromarray(read_photo(visitor))
        panel = ImageOps.fit(portrait, (panel_width, height), centering=(0.5, 0.9))
        group = np.hstack((group[:, :-panel_width], np.asarray(panel)))
        group[:, -panel_width : -panel_width + 5] = 255
    return sheet[:mid, :mid], sheet[:mid, mid:], group


def sample_class(references):
    book = Register()
    rng = Random(212)
    for i, name in enumerate(NAMES):
        book.add(Student(f"AI-{101 + i}", name), references[i] if i < 2 else None)

    today = date.today()
    for offset, count in enumerate([7, 10, 8, 11, 9, 12, 10, 7, 9, 11, 8]):
        day = today - timedelta(days=offset)
        book.open_lesson(DEFAULT_LESSON, day)
        # Keep the two enrolled students unchecked today for the group scan.
        students = range(103 if offset == 0 else 101, 113)
        for index, roll in enumerate(rng.sample(students, count)):
            when = datetime.combine(day, time(9, index + 1, rng.randrange(60)))
            book.mark(f"AI-{roll}", DEFAULT_LESSON, when)
    return book


def demo_faces():
    left, right, _ = photos()
    return enroll(left), enroll(right)
