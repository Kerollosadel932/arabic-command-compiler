"""Interactive Arabic line editor for legacy Windows consoles (PowerShell 5.1 / conhost).

Maintains an internal buffer in strict logical Unicode order while rendering
connected, right-to-left Arabic glyphs on screen during typing. Falls back to
standard Python input() in non-interactive streams and native-RTL terminals
(such as Windows Terminal and VS Code).
"""

import os
import sys
from typing import Callable, List, Optional, TextIO, Tuple

from src.display import (
    BIDI_SUPPORT_AVAILABLE,
    format_for_terminal,
    terminal_supports_native_rtl,
)

try:
    import msvcrt
except ImportError:  # pragma: no cover - POSIX fallback
    msvcrt = None  # type: ignore[assignment]


def should_use_arabic_line_editor() -> bool:
    """Return True when the raw Windows console Arabic line editor should be used."""
    if os.name != "nt" or msvcrt is None or not BIDI_SUPPORT_AVAILABLE:
        return False
    if terminal_supports_native_rtl():
        return False
    return bool(
        sys.stdin is not None
        and sys.stdout is not None
        and sys.stdin.isatty()
        and sys.stdout.isatty()
    )


def _split_prompt(prompt: str) -> Tuple[str, str]:
    """Split a prompt into any multi-line prefix and its final interactive line."""
    if "\n" not in prompt:
        return "", prompt
    head, tail = prompt.rsplit("\n", 1)
    return head + "\n", tail


def render_editor_line(
    line_prompt: str, logical_chars: List[str], prev_visual_len: int
) -> Tuple[str, int]:
    """Build a single-line terminal redraw sequence and return (sequence, visual_len)."""
    logical_text = "".join(logical_chars)
    visual_text = format_for_terminal(logical_text, force_bidi=True)
    clear_len = max(0, prev_visual_len - len(visual_text))
    padding = " " * clear_len
    backspace = "\b" * clear_len
    return f"\r{line_prompt}{visual_text}{padding}{backspace}", len(visual_text)


def read_line_with_editor(
    prompt: str = "> ",
    *,
    get_char: Optional[Callable[[], str]] = None,
    out: Optional[TextIO] = None,
) -> str:
    """Read one line interactively, rendering shaped RTL Arabic while keeping logical order."""
    reader = get_char if get_char is not None else msvcrt.getwch
    stream = out if out is not None else sys.stdout

    prefix, raw_line_prompt = _split_prompt(prompt)
    line_prompt = format_for_terminal(raw_line_prompt, force_bidi=True)
    if prefix:
        stream.write(format_for_terminal(prefix, force_bidi=True))
    stream.write(line_prompt)
    stream.flush()

    buffer: List[str] = []
    prev_visual_len = 0

    while True:
        ch = reader()

        # Enter submits the logical line
        if ch in ("\r", "\n"):
            sequence, _ = render_editor_line(line_prompt, buffer, prev_visual_len)
            stream.write(sequence + "\n")
            stream.flush()
            return "".join(buffer)

        # Ctrl+C cancels input
        if ch == "\x03":
            stream.write("\n")
            stream.flush()
            raise KeyboardInterrupt

        # Ctrl+D / Ctrl+Z signals EOF when line is empty
        if ch in ("\x04", "\x1a") and not buffer:
            stream.write("\n")
            stream.flush()
            raise EOFError

        # Backspace removes the last logical character
        if ch in ("\x08", "\x7f"):
            if buffer:
                buffer.pop()
                sequence, prev_visual_len = render_editor_line(
                    line_prompt, buffer, prev_visual_len
                )
                stream.write(sequence)
                stream.flush()
            continue

        # Escape clears the current line
        if ch == "\x1b":
            if buffer:
                buffer.clear()
                sequence, prev_visual_len = render_editor_line(
                    line_prompt, buffer, prev_visual_len
                )
                stream.write(sequence)
                stream.flush()
            continue

        # Extended keys (arrows, function keys, Delete) send a 2-char sequence
        if ch in ("\x00", "\xe0"):
            reader()
            continue

        # Ignore other non-printable control characters
        if ord(ch) < 32:
            continue

        buffer.append(ch)
        sequence, prev_visual_len = render_editor_line(
            line_prompt, buffer, prev_visual_len
        )
        stream.write(sequence)
        stream.flush()


def read_interactive_line(prompt: str = "> ") -> str:
    """Read a line using the Arabic line editor in legacy consoles or standard input()."""
    if should_use_arabic_line_editor():
        return read_line_with_editor(prompt)
    return input(format_for_terminal(prompt))
