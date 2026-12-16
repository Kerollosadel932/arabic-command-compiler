"""Centralized terminal display formatting for Arabic RTL text.

Applies Arabic contextual glyph reshaping (arabic-reshaper) and Bidirectional
reordering (python-bidi) strictly at the terminal output boundary so that
classic consoles such as Windows PowerShell 5.1 render Arabic text connected
and right-to-left without mutating compiler internals.
"""

from typing import Any

try:
    import arabic_reshaper
    from bidi.algorithm import get_display

    BIDI_SUPPORT_AVAILABLE = True
except ImportError:  # pragma: no cover - fallback when optional display deps are absent
    arabic_reshaper = None  # type: ignore[assignment]
    get_display = None  # type: ignore[assignment]
    BIDI_SUPPORT_AVAILABLE = False


def _is_arabic_letter(ch: str) -> bool:
    """Return True if character is a standard logical Arabic letter."""
    return ("\u0621" <= ch <= "\u064A") or ("\u0671" <= ch <= "\u06D3") or ch == "\u06D5"


def _is_presentation_form(ch: str) -> bool:
    """Return True if character is already an Arabic Presentation Form glyph."""
    return ("\uFB50" <= ch <= "\uFDFF") or ("\uFE70" <= ch <= "\uFEFF")


def _format_line(line: str) -> str:
    """Shape and reorder a single line containing unshaped Arabic letters."""
    if not BIDI_SUPPORT_AVAILABLE or not line:
        return line

    # Guard against double-shaping/double-BiDi on already transformed lines.
    if any(_is_presentation_form(ch) for ch in line):
        return line

    # Preserve pure English, numeric, operator, and IR lines verbatim.
    if not any(_is_arabic_letter(ch) for ch in line):
        return line

    reshaped = arabic_reshaper.reshape(line)
    # Use LTR paragraph base direction so English headings, line numbers,
    # and tabular columns keep their left-to-right terminal layout while
    # Arabic spans are shaped and ordered right-to-left.
    return get_display(reshaped, base_dir="L")


def format_for_terminal(text: str) -> str:
    """Transform Arabic text for visual terminal display without altering compiler data."""
    if not text or not BIDI_SUPPORT_AVAILABLE:
        return text
    return "\n".join(_format_line(line) for line in text.split("\n"))


def display_print(*args: Any, sep: str = " ", end: str = "\n", **kwargs: Any) -> None:
    """Print text to the terminal after applying Arabic display formatting."""
    text = sep.join(str(arg) for arg in args)
    print(format_for_terminal(text), end=end, **kwargs)
