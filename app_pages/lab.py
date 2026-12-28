"""A reversible demonstration of what the threshold does."""

import math

import streamlit as st

from core.demo import demo_faces, photos
from core.vision import detect, nearest, resize


@st.cache_data(show_spinner="Measuring face distances…")
def experiment():
    group = photos()[2]
    a, b = demo_faces()
    references = [("AI-101", "Haris Malik", a), ("AI-102", "Noor Sami", b)]
    points = []
    for _, vector in detect(resize(group)):
        # An infinite cutoff keeps the closest name even for a visitor. The slider decides later.
        match, distance = nearest(references, vector, math.inf)
        points.append((match[1], distance))
    return group, points


st.title("Match lab", anchor=False)
st.caption("Try a different cutoff on the sample group. This experiment never writes to the register.")
image, points = experiment()
left, right = st.columns([1.6, 1])
with left:
    st.image(image, width="stretch", alt="From left to right, Haris, Noor and an unregistered visitor.")
    trial = st.slider("Experimental distance cutoff", 0.10, 0.75, 0.52, 0.01, key="trial")
    st.caption(
        "Try 0.20 to reject both students, then 0.65 to see why a loose cutoff can let a visitor through."
    )
with right.card(
    "What would happen?",
    icon=":material/compare_arrows:",
    caption="From left to right  ·  smaller is closer",
):
    for actual, (candidate, distance) in zip(["Haris Malik", "Noor Sami", "Visitor"], points):
        # Changing the slider reuses the distances and never writes attendance.
        answer = candidate if distance <= trial else "Unknown"
        correct = answer == ("Unknown" if actual == "Visitor" else actual)
        st.markdown(f"**{actual}**   →   {answer}")
        st.progress(min(distance, 1.0))
        st.badge(
            f"{distance:.3f}  ·  {'Correct' if correct else 'Wrong decision'}",
            color="green" if correct else "orange",
        )
with st.expander("Decision rule", icon=":material/functions:"):
    st.latex(r"d(x,y) = \sqrt{\sum_{i=1}^{128} (x_i-y_i)^2}")
    st.write(
        "Each face is a point with 128 coordinates. We find the shortest distance to the class, then check the cutoff. A distance is not a percentage."
    )
