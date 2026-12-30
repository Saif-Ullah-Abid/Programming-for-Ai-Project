"""Optional standalone OpenCV view, using the same local class as the dashboard."""

import argparse
from datetime import date

import cv2

from core.hadia_register import DEFAULT_LESSON, classroom
from core.saif_vision import scan


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lesson", default=DEFAULT_LESSON)
    parser.add_argument("--camera", type=int, default=0)
    args = parser.parse_args()
    lesson = " ".join(args.lesson.split()) or DEFAULT_LESSON
    book = classroom()
    if not book.faces():
        raise SystemExit("Turn off Demo mode and enroll a portrait in Students first.")
    camera = cv2.VideoCapture(args.camera)
    today = date.today()
    try:
        if not camera.isOpened():
            raise SystemExit("Camera unavailable. Check permissions or try --camera 1.")
        book.open_lesson(lesson, today)
        while date.today() == today:
            ok, frame = camera.read()
            if not ok:
                break
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            image, results = scan(rgb, book, lesson, live=True)
            cv2.imshow("Rollmark | Q to stop", cv2.cvtColor(image, cv2.COLOR_RGB2BGR))
            for result in results:
                if result.status in ("Recorded", "Late"):
                    print(f"{result.name} · {result.status}")
            if cv2.waitKey(1) & 255 in (ord("q"), 27):
                break
    finally:
        # Free the camera even when a frame fails or the user closes the scanner.
        camera.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
