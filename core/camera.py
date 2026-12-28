"""The camera belongs to this browser session and is released on disconnect."""

import cv2
import streamlit as st


# Reuse the laptop camera across screen refreshes and release it when the session ends.
@st.cache_resource(scope="session", on_release=lambda camera: camera.release(), show_spinner=False)
def camera():
    return cv2.VideoCapture(0)


def stop_camera():
    if st.session_state.get("running"):
        camera.clear()
    st.session_state.running = False
