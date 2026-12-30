"""A fictional class. Nothing here reads or writes the classroom database."""

from datetime import date, datetime, time, timedelta
from random import Random

from core.hadia_register import DEFAULT_LESSON, ROOT, Register
from core.izaz_student import Student
from core.saif_vision import enroll, read_photo

NAMES = [
    "Haris Malik",
    "Zain Ahmed",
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
    # Only the two top portraits are enrolled. The group is one image to scan.
    sheet = read_photo(ROOT / "assets/class.png")
    mid = len(sheet) // 2
    local_group = ROOT / "assets/group.png"
    group = read_photo(local_group) if local_group.is_file() else sheet[mid:]
    return sheet[:mid, :mid], sheet[:mid, mid:], group


def sample_class(references):
    book = Register()
    # A fixed seed gives the same starting attendance each time the demo is reset.
    rng = Random(212)
    for i, name in enumerate(NAMES):
        book.add(Student(f"AI-{101 + i}", name), references[i] if i < 2 else None)

    today = date.today()
    # The first number is today's check-ins. Each later number goes back one day.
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
