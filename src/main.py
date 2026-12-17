"""Console CLI entry point for the Arabic Command Compiler."""

import argparse
import os
from pathlib import Path
import sys
from typing import List, Optional

_PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from src.compiler import ArabicCommandCompiler
from src.display import (
    LEGACY_BIDI_AVAILABLE,
    format_compilation_report,
    print_terminal,
)

BANNER = """
================================================================
           Arabic Command Compiler (CS321 - AASTMT)
   Lexical | Syntax | Semantic | Intermediate Code | Execution
================================================================
""".strip("\n")

COMMANDS_HELP = """
Supported Arabic Commands:
  عرف <var>            Declare a variable          (e.g., عرف س)
  <var> = <expr>       Assign an expression        (e.g., س = (ص + 3) * 2)
  اجمع <var1> <var2>   Add: var1 = var1 + var2     (e.g., اجمع س ص)
  اطرح <var1> <var2>   Subtract: var1 - var2       (e.g., اطرح س ص)
  اطبع <var>           Print variable value        (e.g., اطبع س)
  لو <cond>            Start a conditional block   (e.g., لو س > 10)
  وإلا                 Optional alternative block  (e.g., وإلا)
  نهاية                Close the conditional block (e.g., نهاية)
  انتهى                End program execution       (e.g., انتهى)

Expressions:
  Operators : +  -  *  /          (* and / bind tighter than + and -)
  Grouping  : ( )                 (e.g., س = (ص + 3) * 2)
  Operands  : numbers and declared variables, including س = ص
  Division  : integer division, truncated toward zero

Conditions:
  Operators : ==  !=  >  <  >=  <=   (a single '=' also means equality here)
  Example   :
      لو س > 10
      اطبع س
      وإلا
      اطبع ص
      نهاية
""".strip("\n")

SAMPLE_PROGRAM = """عرف س
عرف ص
س = 10
ص = 20
اجمع س ص
اطبع س
س = (ص + 3) * 2
اطبع س
لو س > 50
اطبع س
وإلا
اطبع ص
نهاية
انتهى"""


def configure_utf8_io() -> None:
    """Configure UTF-8 console streams when supported by the host runtime."""
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            try:
                reconfigure(encoding="utf-8", errors="replace")
            except OSError:
                pass


def compile_file(
    file_path: str,
    compiler: ArabicCommandCompiler,
    *,
    show_tokens: bool = False,
    require_end: bool = False,
    legacy_bidi: bool = False,
) -> int:
    """Read a UTF-8 Arabic program file, compile and execute it, and print the report."""
    path = Path(file_path.lstrip("\ufeff").strip())
    if not path.is_file():
        print_terminal(f"Error: File not found: {path}", legacy_bidi=legacy_bidi)
        return 1

    try:
        source = path.read_text(encoding="utf-8-sig")
    except OSError as exc:
        print_terminal(f"Error reading file '{path}': {exc}", legacy_bidi=legacy_bidi)
        return 1

    print_terminal(f"Source File: {path}", legacy_bidi=legacy_bidi)
    print_terminal("-" * 64, legacy_bidi=legacy_bidi)
    print_terminal(source.rstrip(), legacy_bidi=legacy_bidi)
    print_terminal("-" * 64, legacy_bidi=legacy_bidi)

    result = compiler.compile_and_run(source, require_end=require_end)
    report = format_compilation_report(result, show_tokens=show_tokens)
    print_terminal(report, legacy_bidi=legacy_bidi)
    return 0 if result.success else 1


def read_multiline_input(*, legacy_bidi: bool = False) -> Optional[str]:
    """Read multiline Arabic commands from standard input without altering source text."""
    print_terminal(
        "\nEnter Arabic commands line by line.\n"
        "Type 'run' (or 'تشغيل') on a new line to execute, or 'cancel' to abort.\n"
        "Tip: For large programs or legacy consoles, use option 2 to load a UTF-8 .txt file.",
        legacy_bidi=legacy_bidi,
    )
    lines: List[str] = []
    while True:
        try:
            raw_line = input("> ")
        except EOFError:
            break
        except KeyboardInterrupt:
            print_terminal("\nInput cancelled.", legacy_bidi=legacy_bidi)
            return None

        cleaned = raw_line.lstrip("\ufeff")
        stripped = cleaned.strip()
        if stripped.lower() in ("run", "تشغيل", "ﺗﺸﻐﻴﻞ"):
            break
        if stripped.lower() in ("cancel", "رجوع", "ﺭﺟﻮﻉ"):
            return None
        lines.append(cleaned)

    return "\n".join(lines)


def run_interactive(
    compiler: ArabicCommandCompiler,
    *,
    require_end: bool = False,
    legacy_bidi: bool = False,
) -> None:
    """Run the interactive console menu."""
    print_terminal(BANNER, legacy_bidi=legacy_bidi)

    while True:
        print_terminal("\nMain Menu:", legacy_bidi=legacy_bidi)
        print_terminal("  1. Enter multiline Arabic program", legacy_bidi=legacy_bidi)
        print_terminal("  2. Load and run program from a UTF-8 .txt file", legacy_bidi=legacy_bidi)
        print_terminal("  3. Run built-in sample program", legacy_bidi=legacy_bidi)
        print_terminal("  4. Show supported Arabic commands", legacy_bidi=legacy_bidi)
        print_terminal("  5. Exit", legacy_bidi=legacy_bidi)

        try:
            choice = input("\nSelect an option (1-5): ").lstrip("\ufeff").strip()
        except (EOFError, KeyboardInterrupt):
            print_terminal("\nExiting Arabic Command Compiler. Goodbye!", legacy_bidi=legacy_bidi)
            break

        if choice == "1":
            source = read_multiline_input(legacy_bidi=legacy_bidi)
            if source is None:
                continue
            if not source.strip():
                print_terminal("No source code entered.", legacy_bidi=legacy_bidi)
                continue
            print_terminal("", legacy_bidi=legacy_bidi)
            result = compiler.compile_and_run(source, require_end=require_end)
            print_terminal(format_compilation_report(result), legacy_bidi=legacy_bidi)

        elif choice == "2":
            try:
                file_path = input("Enter file path: ").lstrip("\ufeff").strip().strip('"').strip("'")
            except (EOFError, KeyboardInterrupt):
                continue
            if not file_path:
                print_terminal("No file path provided.", legacy_bidi=legacy_bidi)
                continue
            print_terminal("", legacy_bidi=legacy_bidi)
            compile_file(
                os.path.expanduser(file_path),
                compiler,
                require_end=require_end,
                legacy_bidi=legacy_bidi,
            )

        elif choice == "3":
            print_terminal("\n--- Sample Program ---", legacy_bidi=legacy_bidi)
            print_terminal(SAMPLE_PROGRAM, legacy_bidi=legacy_bidi)
            print_terminal("----------------------\n", legacy_bidi=legacy_bidi)
            result = compiler.compile_and_run(SAMPLE_PROGRAM, require_end=require_end)
            print_terminal(format_compilation_report(result), legacy_bidi=legacy_bidi)

        elif choice == "4":
            print_terminal(f"\n{COMMANDS_HELP}", legacy_bidi=legacy_bidi)

        elif choice == "5":
            print_terminal("Exiting Arabic Command Compiler. Goodbye!", legacy_bidi=legacy_bidi)
            break

        else:
            print_terminal("Invalid selection. Please choose a number from 1 to 5.", legacy_bidi=legacy_bidi)


def build_arg_parser() -> argparse.ArgumentParser:
    """Create CLI argument parser."""
    parser = argparse.ArgumentParser(
        description="Arabic Command Compiler (AASTMT CS321 System Programming)"
    )
    parser.add_argument(
        "file",
        nargs="?",
        help="Path to a UTF-8 Arabic command source file (.txt) to compile and execute.",
    )
    parser.add_argument(
        "--tokens",
        action="store_true",
        help="Display lexical tokens when executing a source file.",
    )
    parser.add_argument(
        "--require-end",
        action="store_true",
        help="Require programs to explicitly contain an 'انتهى' statement.",
    )
    parser.add_argument(
        "--legacy-bidi",
        dest="legacy_bidi",
        action="store_true",
        default=None,
        help="Arabic shaping/BiDi for terminals without Arabic support (on by default).",
    )
    parser.add_argument(
        "--no-legacy-bidi",
        dest="legacy_bidi",
        action="store_false",
        help="Disable shaping/BiDi in a terminal that already renders Arabic correctly.",
    )
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    """CLI entry point."""
    configure_utf8_io()
    args = build_arg_parser().parse_args(argv)
    compiler = ArabicCommandCompiler()

    # Shaping is on unless the caller turns it off, so the Arabic output reads
    # correctly in a plain Windows console with no extra flags.
    legacy_bidi = True if args.legacy_bidi is None else args.legacy_bidi
    if legacy_bidi and not LEGACY_BIDI_AVAILABLE:
        print(
            "Note: Arabic shaping needs two optional packages. Run: "
            "python -m pip install arabic-reshaper python-bidi",
            file=sys.stderr,
        )
        legacy_bidi = False

    if args.file:
        print_terminal(BANNER, legacy_bidi=legacy_bidi)
        return compile_file(
            args.file,
            compiler,
            show_tokens=args.tokens,
            require_end=args.require_end,
            legacy_bidi=legacy_bidi,
        )

    run_interactive(
        compiler,
        require_end=args.require_end,
        legacy_bidi=legacy_bidi,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
