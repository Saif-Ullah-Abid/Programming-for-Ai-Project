# The form collects a student's details. Student validates them and Register saves them.
import streamlit as st

from core.hadia_register import Register
from core.hadia_ui import page_title
from core.izaz_student import Student
from core.saif_vision import enroll, nearest, read_photo

state = st.session_state
book = state.book
roster = book.students()
page_title(
    "Students",
    __file__,
    [
        ("A student object checks the roll number, name and optional email before saving.", Student),
        ("One clear portrait becomes 128 numbers that describe the face.", enroll),
        (
            "SQLite keeps the profile and optional vector. Manual enrolment needs no portrait.",
            Register.add,
        ),
    ],
)
st.caption(
    "One roster for all lessons. Portraits are converted to vectors and the original photos are discarded after use."
)
if "saved" in state:
    st.success(state.pop("saved"))

options = ["Add student"] if roster.empty else ["Add student", "Edit", "Remove face", "Remove student"]
action = st.segmented_control(
    "Action",
    options,
    required=True,
    default=options[0],
    label_visibility="collapsed",
    key=f"action_{state.demo}_{roster.empty}",
)
current = {}
if action != "Add student":
    selected = st.selectbox(
        "Select student",
        roster.roll,
        key=f"student_{state.demo}",
        format_func=lambda roll: f"{roll} · {roster[roster.roll == roll].name.iloc[0]}",
    )
    current = roster[roster.roll == selected].iloc[0].to_dict()

# Removing just the face keeps the student and their previous attendance.
if action == "Remove face":
    st.write(
        "This clears the stored face vector. Attendance history stays on file and future check-ins are manual."
    )
    if st.button("Remove face vector", disabled=current["face"] == "Manual"):
        book.forget_face(selected)
        state.saved = f"Removed face data for {selected}."
        st.rerun()
elif action == "Remove student":
    st.warning("Removing a student also removes their face vector and all their attendance history.")
    confirm = st.checkbox(f"Delete all records for {selected}", key=f"delete_{state.demo}_{selected}")
    if st.button("Remove permanently", disabled=not confirm):
        book.remove(selected)
        state.saved = f"Removed {selected}."
        st.rerun()
else:
    edit = action == "Edit"
    profile = f"{state.demo}_{current.get('roll', 'new')}_{state.get('revision', 0)}"
    with st.container(border=True):
        left, right = st.columns([1, 1], gap="large")
        with right:
            st.subheader("Reference portrait", icon=":material/portrait:", anchor=False)
            skip = "Keep existing" if edit else "Manual only"
            source = st.segmented_control(
                "Portrait source",
                ["Upload", "Camera", skip],
                required=True,
                default=skip if edit else "Upload",
                label_visibility="collapsed",
            )
            photo = None
            if source == "Upload":
                photo = st.file_uploader(
                    "One front-facing photo",
                    type=["jpg", "jpeg", "png"],
                    max_upload_size=12,
                    key=f"upload_{profile}",
                )
                st.caption("Use even light and a sharp image. Group photos are rejected.")
            elif source == "Camera":
                photo = st.camera_input("Take a front-facing photo", key=f"camera_{profile}")
            else:
                st.caption(
                    "Leave the current face settings unchanged."
                    if edit
                    else "This student can check in manually without providing a portrait."
                )
        with left:
            st.subheader("Student details", icon=":material/badge:", anchor=False)
            agreed = False
            with st.form(f"profile_{profile}", border=False):
                name = st.text_input("Full name", current.get("name", ""), max_chars=60)
                a, b = st.columns(2)
                roll = a.text_input("Roll number", current.get("roll", ""), disabled=edit, max_chars=30)
                section = b.text_input("Section", current.get("section", "BS AI - Yellow"), max_chars=40)
                email = st.text_input("Email (optional)", current.get("email", ""))
                if source != skip:
                    agreed = st.checkbox("The student agreed to face matching.")
                save = st.form_submit_button(
                    "Save changes" if edit else "Add student",
                    type="primary",
                    icon=":material/person_add:",
                    width="stretch",
                )
    if save:
        try:
            student = Student(roll, name, section, email)
            # A manual profile needs no portrait. An edit can also keep the existing one.
            vector = None
            if source != skip:
                if not photo or not agreed:
                    raise ValueError(
                        "Provide a portrait and confirm permission, or choose the option without a new portrait."
                    )
                vector = enroll(read_photo(photo))
                # Compare with other rolls only, so a student can update their own portrait.
                others = [face for face in book.faces() if face[0] != student.roll]
                # Block only close duplicates. Two different students can look similar.
                match, _ = nearest(others, vector, 0.40)
                if match:
                    raise ValueError(f"Portrait resembles {match[0]}. Check the student before saving.")
            book.add(student, vector, replace=edit)
            # A new widget key clears the previous student's uploaded photo.
            state.revision = state.get("revision", 0) + 1
            state.saved = f"Saved {student.name} ({student.roll})."
            st.rerun()
        except ValueError as error:
            st.error(str(error))

with st.card(f"Class list   ·   {len(roster)} students", icon=":material/group:"):
    st.dataframe(
        roster.rename(columns=str.title),
        hide_index=True,
        height=245,
        alt="Student roll numbers, names, sections, email and face enrollment status",
    )
