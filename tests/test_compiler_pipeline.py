"""End-to-end integration tests for the Arabic Command Compiler pipeline and CLI."""

import unittest
from pathlib import Path
from unittest.mock import patch

from src.compiler import ArabicCommandCompiler
from src.main import normalize_user_input, read_multiline_input, render_compilation_report


_PROJECT_ROOT = Path(__file__).resolve().parent.parent


class TestCompilerPipeline(unittest.TestCase):
    def setUp(self) -> None:
        self.compiler = ArabicCommandCompiler()

    def test_valid_example_file(self) -> None:
        source = (_PROJECT_ROOT / "examples" / "valid_program.txt").read_text(encoding="utf-8")
        result = self.compiler.compile_and_run(source)
        self.assertTrue(result.success)
        self.assertIsNotNone(result.ir_result)
        self.assertIsNotNone(result.execution_result)
        self.assertEqual(result.execution_result.printed_values, [("س", 30), ("ص", 20)])

        report = render_compilation_report(result, show_tokens=True)
        self.assertIn("--- Intermediate Code ---", report)
        self.assertIn("--- Execution Results ---", report)
        self.assertIn("ADD S, SAD", report)

    def test_invalid_example_file(self) -> None:
        source = (_PROJECT_ROOT / "examples" / "invalid_program.txt").read_text(encoding="utf-8")
        result = self.compiler.compile_and_run(source)
        self.assertFalse(result.success)
        self.assertEqual(result.failed_phase, "Semantic Analysis")
        self.assertIn("Variable ع is not declared", result.errors[0].message)

    def test_pipeline_stops_at_lexical_phase(self) -> None:
        result = self.compiler.compile_and_run("اقسم س ص\n= 10")
        self.assertFalse(result.success)
        self.assertEqual(result.failed_phase, "Lexical Analysis")
        self.assertIsNone(result.parse_result)
        self.assertIsNone(result.ir_result)

    def test_pipeline_stops_at_syntax_phase(self) -> None:
        result = self.compiler.compile_and_run("عرف س\nس 10=")
        self.assertFalse(result.success)
        self.assertEqual(result.failed_phase, "Syntax Analysis")
        self.assertIsNone(result.semantic_result)
        self.assertIsNone(result.ir_result)

    def test_empty_and_comment_only_program(self) -> None:
        result = self.compiler.compile_and_run("# تعليق فقط\n   \n")
        self.assertTrue(result.success)
        self.assertEqual(result.ir_result.format_lines(), [])
        self.assertEqual(result.execution_result.outputs, [])

    def test_invalid_program_with_valid_prefix_never_partially_executes(self) -> None:
        source = "عرف س\nس = 10\nاطبع س\nاطبع ع\nانتهى"
        result = self.compiler.compile_and_run(source)
        self.assertFalse(result.success)
        self.assertEqual(result.failed_phase, "Semantic Analysis")
        self.assertIsNone(result.ir_result)
        self.assertIsNone(result.execution_result)

    def test_presentation_forms_and_normal_arabic_compile_identically(self) -> None:
        normal_program = (
            "عرف س\n"
            "عرف ص\n"
            "س = 10\n"
            "ص = 20\n"
            "اجمع س ص\n"
            "اطبع س\n"
            "اطبع ص\n"
            "انتهى"
        )
        presentation_program = (
            "ﻋﺮﻑ ﺱ\n"
            "ﻋﺮﻑ ﺹ\n"
            "ﺱ = 10\n"
            "ﺹ = 20\n"
            "ﺍﺟﻤﻊ ﺱ ﺹ\n"
            "ﺍﻃﺒﻊ ﺱ\n"
            "ﺍﻃﺒﻊ ﺹ\n"
            "ﺍﻧﺘﻬﻰ"
        )
        res_normal = self.compiler.compile_and_run(normal_program)
        res_pres = self.compiler.compile_and_run(presentation_program)

        self.assertTrue(res_normal.success)
        self.assertTrue(res_pres.success)
        self.assertEqual(res_pres.ir_result.format_lines(), res_normal.ir_result.format_lines())
        self.assertEqual(res_pres.execution_result.printed_values, [("س", 30), ("ص", 20)])
        self.assertEqual(
            res_pres.execution_result.printed_values,
            res_normal.execution_result.printed_values,
        )

    def test_interactive_multiline_input_normalizes_presentation_forms(self) -> None:
        fake_inputs = [
            "ﻋﺮﻑ ﺱ",
            "ﻋﺮﻑ ﺹ",
            "ﺱ = 10",
            "ﺹ = 20",
            "ﺍﺟﻤﻊ ﺱ ﺹ",
            "ﺍﻃﺒﻊ ﺱ",
            "ﺍﻃﺒﻊ ﺹ",
            "ﺍﻧﺘﻬﻰ",
            "ﺗﺸﻐﻴﻞ",
        ]
        with patch("builtins.input", side_effect=fake_inputs):
            source = read_multiline_input()

        self.assertIsNotNone(source)
        self.assertIn("عرف س", source)
        self.assertEqual(normalize_user_input("ﺱ"), "س")

        result = self.compiler.compile_and_run(source)
        self.assertTrue(result.success)
        self.assertEqual(result.execution_result.printed_values, [("س", 30), ("ص", 20)])

    def test_interactive_visual_presentation_copy_paste_normalizes_cleanly(self) -> None:
        visual_inputs = [
            "ﺱ ﻑﺮﻋ",
            "ﺹ ﻑﺮﻋ",
            "10 = ﺱ",
            "20 = ﺹ",
            "ﺹ ﺱ ﻊﻤﺟﺍ",
            "ﺱ ﻊﺒﻃﺍ",
            "ﺹ ﻊﺒﻃﺍ",
            "ﻰﻬﺘﻧﺍ",
            "ﻞﻴﻐﺸﺗ",
        ]
        with patch("builtins.input", side_effect=visual_inputs):
            source = read_multiline_input()

        self.assertIsNotNone(source)
        result = self.compiler.compile_and_run(source)
        self.assertTrue(result.success)
        self.assertEqual(result.execution_result.printed_values, [("س", 30), ("ص", 20)])
        # Ensure normal invalid assignment syntax is NOT altered
        self.assertEqual(normalize_user_input("10 = س"), "10 = س")


if __name__ == "__main__":
    unittest.main()
