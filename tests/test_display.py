"""Unit tests verifying terminal presentation is decoupled from compiler logic."""

import os
import unittest
from unittest.mock import patch

from src.compiler import ArabicCommandCompiler
from src.display import (
    LEGACY_BIDI_AVAILABLE,
    format_compilation_report,
    format_for_terminal,
)


class TestDisplay(unittest.TestCase):
    def test_default_logical_output_never_modifies_arabic_regardless_of_env(self) -> None:
        sample = "عرف س\nس = 10\nاجمع س ص\nADD: س = 10 + 20 = 30"
        for env in ({}, {"WT_SESSION": "1"}, {"TERM_PROGRAM": "vscode"}):
            with self.subTest(env=env), patch.dict(os.environ, env, clear=True):
                self.assertEqual(format_for_terminal(sample), sample)

    def test_report_formatting_does_not_mutate_compiler_data(self) -> None:
        compiler = ArabicCommandCompiler()
        result = compiler.compile_and_run(
            "عرف س\nعرف ص\nس = 10\nص = 20\nاجمع س ص\nاطبع س\nانتهى"
        )
        report = format_compilation_report(result, show_tokens=True)
        self.assertIn("--- Intermediate Code ---", report)
        self.assertIn("05: ADD S, SAD", report)
        self.assertIn("--- Execution Output ---\n  30", report)
        self.assertIn("Variable Mapping: س -> S, ص -> SAD", report)
        self.assertEqual(result.execution_result.outputs, ["30"])

    def test_mixed_arabic_english_and_numbers_in_report(self) -> None:
        compiler = ArabicCommandCompiler()
        result = compiler.compile_and_run("اطبع ع")
        report = format_compilation_report(result)
        self.assertIn("[Line 1] Semantic Error: Variable ع is not declared.", report)

    @unittest.skipUnless(
        LEGACY_BIDI_AVAILABLE,
        "Optional legacy shaping tests require arabic-reshaper and python-bidi",
    )
    def test_optional_legacy_bidi_preserves_ltr_operators_and_numbers(self) -> None:
        self.assertEqual(
            format_for_terminal("[ADD] س + ص = 30", legacy_bidi=True),
            "[ADD] \ufeb1 + \ufeb9 = 30",
        )
        self.assertEqual(
            format_for_terminal("عرف س", legacy_bidi=True),
            "\ufeb1 \ufed1\ufeae\ufecb",
        )


if __name__ == "__main__":
    unittest.main()
