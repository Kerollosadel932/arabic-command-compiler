"""Terminal presentation and report formatting for the Arabic Command Compiler.

This module is strictly decoupled from compiler logic. By default it outputs
clean, unmodified logical UTF-8 Arabic text without guessing terminal
capabilities from environment variables. Optional legacy console shaping
(arabic-reshaper + python-bidi) is only applied if explicitly requested.
"""

import re
from typing import List, Optional

from src.compiler import CompilationResult

try:
    import arabic_reshaper
    from bidi.algorithm import get_display

    LEGACY_BIDI_AVAILABLE = True
except ImportError:  # pragma: no cover - optional presentation dependency
    arabic_reshaper = None  # type: ignore[assignment]
    get_display = None  # type: ignore[assignment]
    LEGACY_BIDI_AVAILABLE = False

_ARABIC_SPAN_RE = re.compile(
    r"[\u0621-\u064A\u0671-\u06D5]+(?:\s+[\u0621-\u064A\u0671-\u06D5]+)*"
)


def _is_arabic_letter(ch: str) -> bool:
    return ("\u0621" <= ch <= "\u064A") or ("\u0671" <= ch <= "\u06D3") or ch == "\u06D5"


def _is_latin_letter(ch: str) -> bool:
    return ch.isascii() and ch.isalpha()


def _is_presentation_form(ch: str) -> bool:
    return ("\uFB50" <= ch <= "\uFDFF") or ("\uFE70" <= ch <= "\uFEFF")


def _first_strong_is_ltr(line: str) -> bool:
    for ch in line:
        if _is_latin_letter(ch):
            return True
        if _is_arabic_letter(ch):
            return False
    return False


def _shape_span(text: str) -> str:
    return get_display(arabic_reshaper.reshape(text), base_dir="L")


def format_for_terminal(text: str, *, legacy_bidi: bool = False) -> str:
    """Format text for terminal display without altering compiler data.

    Args:
        text: Logical text to display.
        legacy_bidi: If True and optional shaping libraries are installed,
            apply Presentation Forms shaping and BiDi reordering for legacy
            non-BiDi consoles. Defaults to False (logical UTF-8).
    """
    if not text or not legacy_bidi or not LEGACY_BIDI_AVAILABLE:
        return text

    formatted_lines: List[str] = []
    for line in text.split("\n"):
        if not line or any(_is_presentation_form(ch) for ch in line):
            formatted_lines.append(line)
        elif not any(_is_arabic_letter(ch) for ch in line):
            formatted_lines.append(line)
        elif _first_strong_is_ltr(line):
            formatted_lines.append(
                _ARABIC_SPAN_RE.sub(lambda m: _shape_span(m.group(0)), line)
            )
        else:
            formatted_lines.append(_shape_span(line))
    return "\n".join(formatted_lines)


def format_compilation_report(
    result: CompilationResult, *, show_tokens: bool = False
) -> str:
    """Build a clean, logical UTF-8 report of compiler outputs or errors."""
    sections: List[str] = []

    if show_tokens and result.lexer_result is not None:
        token_lines = ["--- Tokens (Lexical Analysis) ---"]
        for tok in result.lexer_result.tokens:
            token_lines.append(f"  {tok}")
        sections.append("\n".join(token_lines))

    if not result.success:
        err_lines = [f"--- Compilation Failed ({result.failed_phase}) ---"]
        for err in result.errors:
            err_lines.append(f"  {err.format()}")
        sections.append("\n".join(err_lines))
        return "\n\n".join(sections)

    sections.append("--- Compilation Status ---\n  All analysis phases passed successfully.")

    if result.ir_result is not None:
        ir_lines = ["--- Intermediate Code ---"]
        if result.ir_result.instructions:
            for idx, inst in enumerate(result.ir_result.instructions, start=1):
                ir_lines.append(f"  {idx:02d}: {inst.format()}")
        else:
            ir_lines.append("  (No instructions generated)")

        if result.ir_result.variable_map:
            mapping_str = ", ".join(
                f"{ar} -> {ir}" for ar, ir in result.ir_result.variable_map.items()
            )
            ir_lines.append(f"  Variable Mapping: {mapping_str}")
        sections.append("\n".join(ir_lines))

    if result.execution_result is not None:
        exec_lines = ["--- Execution Output ---"]
        if result.execution_result.outputs:
            for out in result.execution_result.outputs:
                exec_lines.append(f"  {out}")
        else:
            exec_lines.append("  (No output produced)")
        sections.append("\n".join(exec_lines))

        if result.execution_result.arithmetic_trace:
            trace_lines = ["--- Arithmetic Trace ---"]
            for step in result.execution_result.arithmetic_trace:
                trace_lines.append(f"  {step}")
            sections.append("\n".join(trace_lines))

        symbols = result.execution_result.symbol_table.all_symbols()
        sym_lines = ["--- Symbol Table (Final State) ---"]
        if symbols:
            for entry in symbols:
                val_str = str(entry.value) if entry.initialized else "<uninitialized>"
                sym_lines.append(
                    f"  {entry.name} | declared_line={entry.declared_line} | "
                    f"initialized={entry.initialized} | value={val_str}"
                )
        else:
            sym_lines.append("  (Empty)")
        sections.append("\n".join(sym_lines))

    return "\n\n".join(sections)


def print_terminal(text: str = "", *, legacy_bidi: bool = False) -> None:
    """Write text to stdout using the requested terminal display mode."""
    print(format_for_terminal(text, legacy_bidi=legacy_bidi))
