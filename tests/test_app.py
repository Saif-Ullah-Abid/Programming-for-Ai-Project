import unittest
from base64 import b64encode
from datetime import time
from io import BytesIO
from unittest.mock import patch

import cv2
from PIL import Image
from streamlit.testing.v1 import AppTest

from core.hadia_register import ROOT, Register
from core.izaz_demo import photos
from core.saif_camera import process_frame


class DashboardTests(unittest.TestCase):
    def setUp(self):
        self.app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=40).run()
        self.assertFalse(self.app.exception)

    def test_demo_reset_and_reports(self):
        app = self.app.switch_page("app_pages/saif_scan.py").run()
        app.button(key="scan").click().run()
        self.assertEqual(app.session_state["book"].records().Distance.count(), 2)
        app.switch_page("app_pages/hadia_reports.py").run()
        self.assertEqual(app.metric[3].value, "75.0%")
        app.segmented_control(key="period").set_value("All").run()
        self.assertEqual(len(app.dataframe[0].value), 132)
        app.segmented_control(key="view").set_value("Trends").run()
        self.assertFalse(app.exception)
        app.button(key="reset").click().run()
        app.segmented_control(key="period").set_value("Day").run()
        self.assertEqual(app.metric[1].value, "7")

    def test_registration_and_separate_classroom(self):
        book = Register()
        self.addCleanup(book.db.close)
        with patch("core.hadia_register.classroom", return_value=book):
            app = self.app.switch_page("app_pages/hadia_students.py").run()
            app.toggle(key="demo").set_value(False).run()
            image = BytesIO()
            Image.fromarray(photos()[0]).save(image, format="PNG")
            app.file_uploader[0].upload("student.png", image.getvalue()).run()
            app.main.text_input[0].set_value("Ali Khan")
            app.main.text_input[1].set_value("A1")
            app.checkbox[0].check()
            app.form_submit_button[0].click().run()
            self.assertFalse(app.exception)
            self.assertEqual(len(book.faces()), 1)
            app.toggle(key="demo").set_value(True).run()
            self.assertEqual(len(app.dataframe[0].value), 12)
            self.assertFalse(app.file_uploader[0].value)

    def test_live_frame_and_release(self):
        app = self.app.switch_page("app_pages/saif_scan.py").run()
        app.main.segmented_control[0].set_value("Live camera").run()
        app.button(key="start").click().run()
        self.assertTrue(app.session_state["running"])
        image = cv2.resize(photos()[2], (560, 280))
        ok, jpeg = cv2.imencode(".jpg", cv2.cvtColor(image, cv2.COLOR_RGB2BGR))
        self.assertTrue(ok)
        payload = b64encode(jpeg).decode()
        for i in range(2):
            overlay = process_frame(
                payload, app.session_state["book"], app.session_state["lesson"], 0.52, 30
            )
            self.assertEqual(
                [face["name"] for face in overlay["faces"]], ["Haris Malik", "Zain Ahmed", "Unknown"]
            )
        self.assertEqual(app.session_state["book"].records().Distance.count(), 2)
        app.main.button[0].click().run()
        self.assertFalse(app.session_state["running"])

    def test_camera_unavailable(self):
        app = self.app.switch_page("app_pages/saif_scan.py").run()
        app.main.segmented_control[0].set_value("Live camera").run()
        app.session_state["camera_error"] = True
        app.run()
        self.assertIn("Camera unavailable", app.error[0].value)
        self.assertFalse(app.session_state["running"])
        with self.assertRaises(ValueError):
            process_frame("error", app.session_state["book"], "Test", 0.52, 30)

    def test_bad_schedule_cannot_start(self):
        app = self.app.switch_page("app_pages/saif_scan.py").run()
        app.main.segmented_control[0].set_value("Live camera").run()
        app.main.toggle[0].set_value(True).run()
        app.time_input[0].set_value(time(23, 59)).run()
        self.assertTrue(app.button(key="start").disabled)
        self.assertTrue(app.warning)
        self.assertFalse(app.session_state["running"])

    def test_code_is_available_on_each_page(self):
        for path in ["hadia_overview", "saif_scan", "hadia_reports", "saif_lab", "hadia_students"]:
            app = self.app.switch_page(f"app_pages/{path}.py").run()
            self.assertFalse(app.exception)
            self.assertGreaterEqual(len(app.code), 2)

    def test_no_portrait_without_permission(self):
        app = self.app.switch_page("app_pages/hadia_students.py").run()
        image = BytesIO()
        Image.fromarray(photos()[0]).save(image, format="PNG")
        app.file_uploader[0].upload("portrait.png", image.getvalue()).run()
        app.main.text_input[0].set_value("Ali")
        app.main.text_input[1].set_value("A3")
        app.form_submit_button[0].click().run()
        self.assertIn("permission", app.error[0].value)
        self.assertEqual(len(app.dataframe[0].value), 12)

    def test_manual_and_undo(self):
        app = self.app.switch_page("app_pages/saif_scan.py").run()
        app.main.segmented_control[0].set_value("Manual").run()
        app.main.selectbox[0].select("AI-101").run()
        app.button(key="manual").click().run()
        self.assertFalse(app.exception)
        self.assertEqual((app.dataframe[0].value.Status == "Present").sum(), 8)
        app.checkbox[0].check().run()
        app.main.button[0].click().run()
        self.assertFalse(app.exception)
        self.assertEqual((app.dataframe[0].value.Status == "Present").sum(), 7)
