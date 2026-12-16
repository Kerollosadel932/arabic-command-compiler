"""Centralized terminal display formatting for Arabic RTL text.

Applies Arabic contextual glyph reshaping (arabic-reshaper) and Bidirectional
reordering (python-bidi) strictly at the terminal output boundary when running
in legacy consoles (such as classic Windows PowerShell 5.1 / conhost.exe),
while skipping transformation in terminals that natively support Arabic RTL
(such as Windows Terminal and VS Code).
"""

import os
from typing import Any, Optional

try:
    import arabic_reshaper
    from bidi.algorithm import get_display

    BIDI_SUPPORT_AVAILABLE = True
except ImportError:  # pragma: no cover - fallback when optional display deps are absent
    arabic_reshaper = None  # type: ignore[assignment]
    get_display = None  # type: ignore[assignment]
    BIDI_SUPPORT_AVAILABLE = False


def terminal_supports_native_rtl() -> bool:
    """Return True if the current terminal natively shapes and orders Arabic RTL text."""
    if os.environ.get("WT_SESSION"):
        return True
    if os.environ.get("TERM_PROGRAM", "").lower() == "vscode":
        return True
    if os.environ.get("VSCODE_PID") or os.environ.get("VSCODE_INJECTION"):
        return True
    return False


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


def format_for_terminal(text: str, *, force_bidi: Optional[bool] = None) -> str:
    """Transform Arabic text for visual terminal display without altering compiler data.

    Args:
        text: Logical text to render.
        force_bidi: When None (default), automatically applies shaping/BiDi only
            if the terminal lacks native RTL support. Pass True or False to override.
    """
    if not text or not BIDI_SUPPORT_AVAILABLE:
        return text

    should_apply = (not terminal_supports_native_rtl()) if force_bidi is None else force_bidi
    if not should_apply:
        return text

    return "\n".join(_format_line(line) for line in text.split("\n"))


def display_print(*args: Any, sep: str = " ", end: str = "\n", **kwargs: Any) -> None:
    """Print text to the terminal after applying Arabic display formatting."""
    text = sep.join(str(arg) for arg in args)
    print(format_for_terminal(text), end=end, **kwargs)
