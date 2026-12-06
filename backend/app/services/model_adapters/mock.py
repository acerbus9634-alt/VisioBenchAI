"""Mock adapter for tests and offline demos.

Never touches the network. Every reply is visibly labelled as mocked so a
mocked run can never be mistaken for a real one in a report.

The reply is chosen deterministically from the prompt text (crc32 of the
question), so an offline demo exercises the same evaluator paths as a real
model - multiple choice picks an option, boolean picks true/false, numbers
pick a number - without ever claiming to have looked at the image.
"""

from __future__ import annotations

import re
import zlib

from .base import ModelAdapter

OPTION_LINE = re.compile(r"^\s*([a-z])\)\s*(.+)$", re.MULTILINE)


class MockAdapter(ModelAdapter):
    name = "mock"

    def __init__(self, canned: str | None = None):
        self.canned = canned

    def answer(self, image_path: str, question: str) -> str:
        if self.canned is not None:
            return f"[MOCKED RESPONSE] {self.canned}"

        seed = zlib.crc32(question.encode("utf-8"))

        options = OPTION_LINE.findall(question)
        if options:
            letter, text = options[seed % len(options)]
            pick = text if (seed // len(options)) % 2 else letter
            return f"[MOCKED RESPONSE] {pick}"

        if re.search(r"true or false", question, re.IGNORECASE):
            return "[MOCKED RESPONSE] " + ("true" if seed % 2 else "false")

        return f"[MOCKED RESPONSE] {seed % 100}"
