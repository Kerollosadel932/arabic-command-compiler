"""Unit tests for the interactive Arabic console line editor."""

import io
import os
import unittest
from unittest.mock import patch

from src.display import BIDI_SUPPORT_AVAILABLE
from src.input_editor import (
    read_line_with_editor,
    render_editor_line,
    should_use_arabic_line_editor,
)


@unittest.skipUnless(
    BIDI_SUPPORT_AVAILABLE,
    "arabic-reshaper and python-bidi are required for Arabic line editor tests",
)
class TestArabicInputEditor(unittest.TestCase):
    def test_live_typing_renders_rtl_while_preserving_logical_order(self) -> None:
        keys = iter(list("عرف س\r"))
        out = io.StringIO()

        logical = read_line_with_editor("> ", get_char=lambda: next(keys), out=out)

        self.assertEqual(logical, "عرف س")
        rendered = out.getvalue()
        # Visual output must show shaped RTL glyphs ('ﺱ ﻑﺮﻋ') at completion
        self.assertIn("\ufeb1 \ufed1\ufeae\ufecb", rendered)

    def test_backspace_spaces_and_escape_handling(self) -> None:
        # Type 'عرف ص', backspace 'ص', type 'س', enter
        keys = iter(["ع", "ر", "ف", " ", "ص", "\x08", "س", "\r"])
        out = io.StringIO()
        logical = read_line_with_editor("> ", get_char=lambda: next(keys), out=out)
        self.assertEqual(logical, "عرف س")

        # Type 'اجمع', press Esc to clear, type 'انتهى', enter
        keys2 = iter(list("اجمع") + ["\x1b"] + list("انتهى\r"))
        out2 = io.StringIO()
        logical2 = read_line_with_editor("> ", get_char=lambda: next(keys2), out=out2)
        self.assertEqual(logical2, "انتهى")

    def test_extended_keys_and_control_signals(self) -> None:
        # Simulate arrow key '\xe0H' inside typing 'س = 10'
        keys = iter(["س", "\xe0", "H", " ", "=", " ", "1", "0", "\r"])
        out = io.StringIO()
        logical = read_line_with_editor("> ", get_char=lambda: next(keys), out=out)
        self.assertEqual(logical, "س = 10")

        with self.assertRaises(KeyboardInterrupt):
            read_line_with_editor("> ", get_char=lambda: "\x03", out=io.StringIO())

        with self.assertRaises(EOFError):
            read_line_with_editor("> ", get_char=lambda: "\x1a", out=io.StringIO())

    def test_render_editor_line_clears_shrinking_visual_width(self) -> None:
        seq, vlen = render_editor_line("> ", ["ع", "ر", "ف"], prev_visual_len=5)
        self.assertEqual(vlen, 3)
        self.assertTrue(seq.endswith("  \b\b"))

    def test_editor_disabled_in_native_rtl_or_non_tty(self) -> None:
        with patch.dict(os.environ, {"WT_SESSION": "1"}, clear=True):
            self.assertFalse(should_use_arabic_line_editor())
        with patch.dict(os.environ, {"TERM_PROGRAM": "vscode"}, clear=True):
            self.assertFalse(should_use_arabic_line_editor())


if __name__ == "__main__":
    unittest.main()
