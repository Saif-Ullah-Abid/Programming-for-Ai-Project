"""The browser plays the video. Python checks one small frame at a time."""

from base64 import b64decode
from datetime import date, datetime

import cv2
import numpy as np
import streamlit as st

from core.hadia_register import ROOT
from core.saif_vision import scan

preview = st.components.v2.component(
    "rollmark_live",
    html="""
    <section>
        <video muted autoplay playsinline aria-label="Live camera preview"></video>
        <canvas aria-hidden="true"></canvas>
        <span>Connecting camera…</span>
    </section>
    """,
    css="""
    section {position: relative; background: #101e3f; overflow: hidden; border-radius: 15px;}
    video {display:block; width:100%; aspect-ratio:16/9; object-fit:contain;}
    canvas {position:absolute; inset:0; width:100%; height:100%; object-fit:contain;}
    span {position:absolute; top:12px; left:12px; background:#101e3fea; padding:6px 12px;
          color:white; border-radius:20px; font:600 13px system-ui;}
    """,
    js=(ROOT / "core/saif_preview.js").read_text(),
)


def stop_camera():
    # Removing the component stops the browser's video tracks.
    st.session_state.running = False
    st.session_state.pop("overlay", None)


def process_frame(payload, book, lesson, limit, minutes):
    """Decode a JPEG and return the face boxes in the same order as the names."""
    if not isinstance(payload, str) or not payload or len(payload) > 1_000_000:
        raise ValueError("Invalid camera frame.")
    data = np.frombuffer(b64decode(payload, validate=True), dtype=np.uint8)
    frame = cv2.imdecode(data, cv2.IMREAD_COLOR)
    if frame is None or max(frame.shape) > 640:
        raise ValueError("Unreadable camera frame.")
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    image, results = scan(rgb, book, lesson, limit, minutes, live=True)
    return {
        "width": image.shape[1],
        "height": image.shape[0],
        "faces": [{"box": r.box, "name": r.name, "status": r.status} for r in results],
    }


def receive_frame():
    state = st.session_state
    if not state.running or state.context[2] != date.today():
        return
    frame = state["live_stream"].frame
    try:
        if not frame:
            raise ValueError("Camera unavailable.")
        state.overlay = process_frame(frame, state.book, state.lesson, state.limit, state.minutes)
        state.checks += 1
    except (ValueError, cv2.error):
        stop_camera()
        state.camera_error = True


def live_preview(window):
    state = st.session_state
    closes = None
    if window:
        end = datetime.strptime(window.closes, "%H:%M").time()
        closes = datetime.combine(date.today(), end).timestamp() * 1000
    preview(
        key="live_stream",
        data={"serial": state.checks, "closes": closes, **state.get("overlay", {})},
        on_frame_change=receive_frame,
    )
