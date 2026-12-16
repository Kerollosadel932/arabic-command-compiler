"""Console interface for the Arabic Command Compiler (AASTMT - CS321)."""

import argparse
import os
import re
import sys
import unicodedata
from pathlib import Path
from typing import List, Optional

# Allow running both as `python -m src.main` and `python src/main.py`
_PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from src.compiler import ArabicCommandCompiler, CompilationResult
from src.display import BIDI_SUPPORT_AVAILABLE, display_print, format_for_terminal, get_display


BANNER = """
================================================================
           Arabic Command Compiler (CS321 - AASTMT)
   Lexical | Syntax | Semantic | Intermediate Code | Execution
================================================================
""".strip("\n")

COMMANDS_HELP = """
Supported Arabic Commands:
  عرف <var>           Declare a variable           (e.g., عرف س)
  <var> = <int>       Assign an integer value      (e.g., س = 10)
  اجمع <var1> <var2>  Add: var1 = var1 + var2      (e.g., اجمع س ص)
  اطرح <var1> <var2>  Subtract: var1 = var1 - var2 (e.g., اطرح س ص)
  اطبع <var>          Print variable value         (e.g., اطبع س)
  انتهى               End program execution        (e.g., انتهى)
""".strip("\n")

SAMPLE_PROGRAM = """عرف س
عرف ص
س = 10
ص = 20
اجمع س ص
اطبع س
اطبع ص
انتهى"""


_VISUAL_ASSIGN_RE = re.compile(
    r"^\s*-?[0-9\u0660-\u0669\u06F0-\u06F9]+\s*=\s*[\uFB50-\uFDFF\uFE70-\uFEFF]+\s*$"
)


def _presentation_form_kind(ch: str) -> Optional[str]:
    """Return joining position kind for an Arabic Presentation Form character."""
    if not (("\uFB50" <= ch <= "\uFDFF") or ("\uFE70" <= ch <= "\uFEFF")):
        return None
    name = unicodedata.name(ch, "")
    for kind in ("ISOLATED", "INITIAL", "MEDIAL", "FINAL"):
        if name.endswith(f"{kind} FORM"):
            return kind
    return None


def _is_visual_presentation_line(line: str) -> bool:
    """Return True if a line contains visually BiDi-reversed Presentation Forms."""
    has_pres = False
    kinds: List[Optional[str]] = []
    for ch in line:
        kind = _presentation_form_kind(ch)
        if kind is not None:
            has_pres = True
        kinds.append(kind)

    if not has_pres:
        return False

    if _VISUAL_ASSIGN_RE.match(line):
        return True

    total = len(kinds)
    for idx, kind in enumerate(kinds):
        if kind is None:
            continue
        prev_kind = kinds[idx - 1] if idx > 0 else None
        next_kind = kinds[idx + 1] if idx + 1 < total else None
        if kind in ("FINAL", "MEDIAL") and prev_kind not in ("INITIAL", "MEDIAL"):
            return True
        if kind in ("INITIAL", "MEDIAL") and next_kind not in ("MEDIAL", "FINAL"):
            return True

    return False


def _normalize_line(line: str) -> str:
    """Normalize a single input line (logical or visually copied Presentation Forms)."""
    cleaned = line.lstrip("\ufeff")
    if BIDI_SUPPORT_AVAILABLE and get_display is not None and _is_visual_presentation_line(cleaned):
        cleaned = get_display(cleaned, base_dir="R")
    return unicodedata.normalize("NFKC", cleaned).lstrip("\ufeff")


def normalize_user_input(text: str) -> str:
    """Normalize raw user input (including Presentation Forms) to logical Arabic Unicode."""
    if not text:
        return text
    return "\n".join(_normalize_line(line) for line in text.split("\n"))


def configure_utf8_io() -> None:
    """Ensure UTF-8 encoding for Arabic text on Windows and POSIX consoles."""
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            try:
                reconfigure(encoding="utf-8", errors="replace")
            except OSError:
                pass


def render_compilation_report(
    result: CompilationResult, *, show_tokens: bool = False
) -> str:
    """Format compiler phase outputs, intermediate code, execution results, and errors."""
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
        exec_lines = ["--- Execution Results ---"]
        if result.execution_result.outputs:
            for out in result.execution_result.outputs:
                exec_lines.append(f"  {out}")
        else:
            exec_lines.append("  (No output produced)")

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

        sections.append("\n".join(exec_lines))
        sections.append("\n".join(sym_lines))

    return "\n\n".join(sections)


def compile_file(file_path: str, compiler: ArabicCommandCompiler, *, show_tokens: bool = False) -> int:
    """Read an Arabic source file, compile and execute it, and print the report."""
    normalized_path = normalize_user_input(file_path)
    path = Path(normalized_path)
    if not path.is_file():
        display_print(f"Error: File not found: {normalized_path}")
        return 1

    try:
        source = normalize_user_input(path.read_text(encoding="utf-8-sig"))
    except OSError as exc:
        display_print(f"Error reading file '{normalized_path}': {exc}")
        return 1

    display_print(f"Source File: {path}")
    display_print("-" * 64)
    display_print(source.rstrip())
    display_print("-" * 64)
    result = compiler.compile_and_run(source)
    display_print(render_compilation_report(result, show_tokens=show_tokens))
    return 0 if result.success else 1


def read_multiline_input() -> Optional[str]:
    """Prompt the user to enter multiline Arabic commands."""
    display_print(
        "\nEnter Arabic commands (type 'run' or 'تشغيل' on a new line to execute, 'cancel' to abort):"
    )
    lines: List[str] = []
    while True:
        try:
            line = normalize_user_input(input(format_for_terminal("> ")))
        except EOFError:
            break
        except KeyboardInterrupt:
            display_print("\nInput cancelled.")
            return None

        stripped = line.strip()
        if stripped.lower() in ("run", "تشغيل"):
            break
        if stripped.lower() in ("cancel", "رجوع"):
            return None
        lines.append(line)

    return "\n".join(lines)


def run_interactive(compiler: ArabicCommandCompiler) -> None:
    """Run the interactive console menu loop."""
    display_print(BANNER)

    while True:
        display_print("\nMain Menu:")
        display_print("  1. Enter multiline Arabic program")
        display_print("  2. Load and run program from a file")
        display_print("  3. Run built-in sample program")
        display_print("  4. Show supported Arabic commands")
        display_print("  5. Exit")

        try:
            choice = normalize_user_input(
                input(format_for_terminal("\nSelect an option (1-5): "))
            ).strip()
        except (EOFError, KeyboardInterrupt):
            display_print("\nExiting Arabic Command Compiler. Goodbye!")
            break

        if choice == "1":
            source = read_multiline_input()
            if source is None:
                continue
            if not source.strip():
                display_print("No source code entered.")
                continue
            display_print()
            result = compiler.compile_and_run(source)
            display_print(render_compilation_report(result))

        elif choice == "2":
            try:
                file_path = (
                    normalize_user_input(input(format_for_terminal("Enter file path: ")))
                    .strip()
                    .strip('"')
                    .strip("'")
                )
            except (EOFError, KeyboardInterrupt):
                continue
            if not file_path:
                display_print("No file path provided.")
                continue
            display_print()
            compile_file(os.path.expanduser(file_path), compiler)

        elif choice == "3":
            display_print("\n--- Sample Program ---")
            display_print(SAMPLE_PROGRAM)
            display_print("----------------------\n")
            result = compiler.compile_and_run(SAMPLE_PROGRAM)
            display_print(render_compilation_report(result))

        elif choice == "4":
            display_print(f"\n{COMMANDS_HELP}")

        elif choice == "5":
            display_print("Exiting Arabic Command Compiler. Goodbye!")
            break

        else:
            display_print("Invalid selection. Please choose a number from 1 to 5.")


def build_arg_parser() -> argparse.ArgumentParser:
    """Build CLI argument parser."""
    parser = argparse.ArgumentParser(
        description="Arabic Command Compiler (AASTMT CS321 System Programming)"
    )
    parser.add_argument(
        "file",
        nargs="?",
        help="Optional path to an Arabic command source file (.txt) to compile and run.",
    )
    parser.add_argument(
        "--tokens",
        action="store_true",
        help="Display lexical tokens when running a file.",
    )
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    """Entry point for the Arabic Command Compiler console application."""
    configure_utf8_io()
    args = build_arg_parser().parse_args(argv)
    compiler = ArabicCommandCompiler()

    if args.file:
        display_print(BANNER)
        return compile_file(args.file, compiler, show_tokens=args.tokens)

    run_interactive(compiler)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
