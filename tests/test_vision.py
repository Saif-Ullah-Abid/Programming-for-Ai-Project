import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from io import BytesIO

import numpy as np

from core.hadia_register import DEFAULT_LESSON
from core.izaz_demo import demo_faces, photos, sample_class
from core.saif_vision import enroll, nearest, read_photo, scan


class VisionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.references = demo_faces()
        cls.group = photos()[2]

    def test_empty_roster_and_cutoff_boundary(self):
        query = np.zeros(128)
        self.assertEqual(nearest([], query, 0.52), (None, None))
        vector = query.copy()
        vector[0] = 0.52
        faces = [("A", "Ali", vector)]
        self.assertIsNotNone(nearest(faces, query, 0.52)[0])
        self.assertIsNone(nearest(faces, query, 0.51)[0])

    def test_corrupt_dark_and_group_portraits(self):
        with self.assertRaises(ValueError):
            read_photo(BytesIO(b"broken"))
        with self.assertRaises(ValueError):
            enroll(np.zeros((200, 200, 3), dtype=np.uint8))
        with self.assertRaisesRegex(ValueError, "3 faces"):
            enroll(self.group)

    def test_group_and_repeat(self):
        book = sample_class(self.references)
        self.addCleanup(book.db.close)
        self.assertEqual([len(v) for v in self.references], [128, 128])
        _, results = scan(self.group, book, DEFAULT_LESSON)
        self.assertEqual([r.name for r in results], ["Haris Malik", "Zain Ahmed", "Unknown"])
        self.assertEqual([r.status for r in results], ["Recorded", "Recorded", "Unknown"])
        _, again = scan(self.group, book, DEFAULT_LESSON)
        self.assertEqual([r.status for r in again], ["Cooldown", "Cooldown", "Unknown"])
        rows = book.records(date.today().isoformat())
        self.assertEqual((rows.Status == "Present").sum(), 9)
        self.assertEqual(rows.Distance.count(), 2)

    def test_two_tabs_use_the_same_model_safely(self):
        from core.saif_vision import detect, resize

        images = [resize(self.group, width) for width in (560, 840, 560, 840)]
        with ThreadPoolExecutor(max_workers=2) as workers:
            results = list(workers.map(detect, images))
        self.assertEqual([len(faces) for faces in results], [3, 3, 3, 3])

    def test_blank_frame(self):
        book = sample_class(self.references)
        self.addCleanup(book.db.close)
        _, results = scan(np.zeros((180, 250, 3), dtype=np.uint8), book, DEFAULT_LESSON)
        self.assertEqual(results, [])
        self.assertEqual(book.records().Distance.count(), 0)
