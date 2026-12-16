"""Unit tests for the centralized terminal Arabic display formatter."""

import os
import unittest
from unittest.mock import patch

from src.compiler import ArabicCommandCompiler
from src.display import (
    BIDI_SUPPORT_AVAILABLE,
    format_for_terminal,
    terminal_supports_native_rtl,
)
from src.main import COMMANDS_HELP, SAMPLE_PROGRAM, render_compilation_report


@unittest.skipUnless(
    BIDI_SUPPORT_AVAILABLE,
    "arabic-reshaper and python-bidi are required for terminal BiDi shaping tests",
)
class TestDisplayFormatting(unittest.TestCase):
    def test_shapes_and_reorders_arabic_words_in_legacy_console(self) -> None:
        formatted = format_for_terminal("عرف س", force_bidi=True)
        self.assertNotEqual(formatted, "عرف س")
        # Visual RTL order for 'عرف س' places 'س' (U+FEB1) on the left and shaped 'عرف' on the right
        self.assertTrue(formatted.startswith("\ufeb1 "))
        self.assertEqual(formatted, "\ufeb1 \ufed1\ufeae\ufecb")

    def test_skips_shaping_in_native_rtl_terminals(self) -> None:
        with patch.dict(os.environ, {"WT_SESSION": "wt-session-id"}, clear=True):
            self.assertTrue(terminal_supports_native_rtl())
            self.assertEqual(format_for_terminal("عرف س"), "عرف س")

        with patch.dict(os.environ, {"TERM_PROGRAM": "vscode"}, clear=True):
            self.assertTrue(terminal_supports_native_rtl())
            self.assertEqual(format_for_terminal("اجمع س ص"), "اجمع س ص")

        with patch.dict(os.environ, {}, clear=True):
            self.assertFalse(terminal_supports_native_rtl())
            self.assertEqual(format_for_terminal("عرف س"), "\ufeb1 \ufed1\ufeae\ufecb")

    def test_preserves_english_numbers_and_intermediate_code(self) -> None:
        ir_block = (
            "--- Intermediate Code ---\n"
            "  01: DECLARE S\n"
            "  02: MOV S, 10\n"
            "  03: ADD S, SAD\n"
            "  04: END"
        )
        self.assertEqual(format_for_terminal(ir_block, force_bidi=True), ir_block)

    def test_preserves_tabular_and_error_formatting_on_mixed_lines(self) -> None:
        help_out = format_for_terminal(COMMANDS_HELP, force_bidi=True)
        self.assertIn("<var>", help_out)
        self.assertIn("Declare a variable", help_out)
        self.assertIn("(e.g.,", help_out)

        err_line = "  [Line 4] Semantic Error: Variable ع is not declared."
        formatted_err = format_for_terminal(err_line, force_bidi=True)
        self.assertTrue(formatted_err.startswith("  [Line 4] Semantic Error: Variable "))
        self.assertTrue(formatted_err.endswith(" is not declared."))

    def test_idempotent_avoids_double_shaping(self) -> None:
        sample = (
            "عرف س\n"
            "  [ADD] س + ص = 30 (stored in س)\n"
            "  [Line 1, Col 1] Lexical Error: Unknown Command 'اقسم'\n"
            "  01: DECLARE S"
        )
        once = format_for_terminal(sample, force_bidi=True)
        twice = format_for_terminal(once, force_bidi=True)
        self.assertEqual(once, twice)

    def test_compiler_internals_and_logical_report_remain_unmodified(self) -> None:
        compiler = ArabicCommandCompiler()
        result = compiler.compile_and_run(SAMPLE_PROGRAM)
        self.assertTrue(result.success)
        # AST, symbol table, and execution results keep logical Arabic strings
        self.assertEqual(result.execution_result.printed_values, [("س", 30), ("ص", 20)])
        self.assertTrue(result.execution_result.symbol_table.is_declared("س"))

        logical_report = render_compilation_report(result)
        self.assertIn("Variable Mapping: س -> S, ص -> SAD", logical_report)
        self.assertIn("[ADD] س + ص = 30 (stored in س)", logical_report)

        terminal_report = format_for_terminal(logical_report, force_bidi=True)
        self.assertIn("01: DECLARE S", terminal_report)
        self.assertIn("05: ADD S, SAD", terminal_report)
        self.assertNotIn("Variable Mapping: س -> S", terminal_report)


if __name__ == "__main__":
    unittest.main()
