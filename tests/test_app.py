import unittest
from io import BytesIO
from unittest.mock import Mock, patch

import cv2
from PIL import Image
from streamlit.testing.v1 import AppTest

from core.demo import photos
from core.register import ROOT, Register


class DashboardTests(unittest.TestCase):
    def setUp(self):
        self.app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=40).run()
        self.assertFalse(self.app.exception)

    def test_demo_reset_and_reports(self):
        app = self.app.switch_page("app_pages/scan.py").run()
        app.button(key="scan").click().run()
        self.assertEqual(app.session_state["book"].records().Distance.count(), 2)
        app.switch_page("app_pages/reports.py").run()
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
        with patch("core.register.classroom", return_value=book):
            app = self.app.switch_page("app_pages/students.py").run()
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
        frame = cv2.cvtColor(photos()[2], cv2.COLOR_RGB2BGR)
        mock_camera = Mock()
        mock_camera.read.return_value = (True, frame)
        with patch("cv2.VideoCapture", return_value=mock_camera):
            app = self.app.switch_page("app_pages/scan.py").run()
            app.main.segmented_control[0].set_value("Live camera").run()
            app.main.button[0].click().run()
            self.assertFalse(app.exception)
            self.assertEqual(app.session_state["book"].records().Distance.count(), 2)
            app.main.button[0].click().run()
            mock_camera.release.assert_called_once()

    def test_camera_unavailable(self):
        device = Mock()
        device.read.return_value = (False, None)
        with patch("cv2.VideoCapture", return_value=device):
            app = self.app.switch_page("app_pages/scan.py").run()
            app.main.segmented_control[0].set_value("Live camera").run()
            app.main.button[0].click().run()
            self.assertFalse(app.exception)
            self.assertIn("Camera unavailable", app.error[0].value)
            self.assertFalse(app.session_state["running"])
            device.release.assert_called_once()

    def test_no_portrait_without_permission(self):
        app = self.app.switch_page("app_pages/students.py").run()
        image = BytesIO()
        Image.fromarray(photos()[0]).save(image, format="PNG")
        app.file_uploader[0].upload("portrait.png", image.getvalue()).run()
        app.main.text_input[0].set_value("Ali")
        app.main.text_input[1].set_value("A3")
        app.form_submit_button[0].click().run()
        self.assertIn("permission", app.error[0].value)
        self.assertEqual(len(app.dataframe[0].value), 12)

    def test_manual_and_undo(self):
        app = self.app.switch_page("app_pages/scan.py").run()
        app.main.segmented_control[0].set_value("Manual").run()
        app.main.selectbox[0].select("AI-101").run()
        app.button(key="manual").click().run()
        self.assertFalse(app.exception)
        self.assertEqual((app.dataframe[0].value.Status == "Present").sum(), 8)
        app.checkbox[0].check().run()
        app.main.button[0].click().run()
        self.assertFalse(app.exception)
        self.assertEqual((app.dataframe[0].value.Status == "Present").sum(), 7)
