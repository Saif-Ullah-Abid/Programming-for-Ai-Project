"""Validate one student before saving the profile."""

import re
from dataclasses import dataclass


@dataclass
class Student:
    # Python builds the constructor from these four fields.
    roll: str
    name: str
    section: str = "BS AI - Yellow"
    email: str = ""

    def __post_init__(self):
        # This runs automatically after Student(...) so " ai-101 " and "AI-101" share one roll.
        self.roll = self.roll.strip().upper()
        self.name = " ".join(self.name.split())
        self.section = self.section.strip()
        self.email = self.email.strip()
        if not re.fullmatch(r"[A-Z0-9][A-Z0-9_-]{0,29}", self.roll):
            raise ValueError("Use a roll number like AI-105, starting with a letter or digit.")
        if not self.name or not self.name[0].isalpha() or not self.section:
            raise ValueError("Enter a name starting with a letter and a section.")
        if self.email and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", self.email):
            raise ValueError("Check the email address or leave it empty.")
