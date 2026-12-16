"""End-to-end integration tests for the Arabic Command Compiler."""

import io
from pathlib import Path
import unittest
from unittest.mock import patch

from src.compiler import ArabicCommandCompiler
from src.main import read_multiline_input

_PROJECT_ROOT = Path(__file__).resolve().parent.parent


class TestCompilerPipeline(unittest.TestCase):
    def setUp(self) -> None:
        self.compiler = ArabicCommandCompiler()

    def test_valid_example_program_file(self) -> None:
        source = (_PROJECT_ROOT / "examples" / "valid_program.txt").read_text(encoding="utf-8")
        result = self.compiler.compile_and_run(source)
        self.assertTrue(result.success)
        # Source text reaches Lexer completely unchanged
        self.assertEqual(result.lexer_result.raw_source, source)
        self.assertEqual(
            result.ir_result.format_lines(),
            [
                "DECLARE S",
                "DECLARE SAD",
                "MOV S, 10",
                "MOV SAD, 20",
                "ADD S, SAD",
                "PRINT S",
                "END",
            ],
        )
        self.assertEqual(result.execution_result.outputs, ["30"])

    def test_invalid_example_program_file(self) -> None:
        source = (_PROJECT_ROOT / "examples" / "invalid_program.txt").read_text(encoding="utf-8")
        result = self.compiler.compile_and_run(source)
        self.assertFalse(result.success)
        self.assertEqual(result.failed_phase, "Semantic Analysis")
        self.assertIsNone(result.ir_result)
        self.assertIsNone(result.execution_result)
        self.assertIn("Variable ع is not declared", result.errors[0].message)

    def test_utf8_input_and_mixed_arabic_english_numbers_variables(self) -> None:
        source = (
            "عرف var_س\n"
            "عرف var_ص\n"
            "var_س = 100\n"
            "var_ص = 25\n"
            "اطرح var_س var_ص\n"
            "اطبع var_س\n"
            "انتهى"
        )
        result = self.compiler.compile_and_run(source)
        self.assertTrue(result.success)
        self.assertEqual(result.lexer_result.raw_source, source)
        self.assertEqual(result.execution_result.outputs, ["75"])

    def test_interactive_input_reaches_lexer_unchanged(self) -> None:
        typed_lines = [
            "عرف س",
            "عرف ص",
            "س = 10",
            "ص = 20",
            "اجمع س ص",
            "اطبع س",
            "انتهى",
            "تشغيل",
        ]
        with patch("builtins.input", side_effect=typed_lines), patch(
            "sys.stdout", new_callable=io.StringIO
        ):
            source = read_multiline_input()

        expected_source = "\n".join(typed_lines[:-1])
        self.assertEqual(source, expected_source)

        result = self.compiler.compile_and_run(source)
        self.assertTrue(result.success)
        self.assertEqual(result.lexer_result.raw_source, expected_source)
        self.assertEqual(result.execution_result.outputs, ["30"])

    def test_error_stops_before_later_phases(self) -> None:
        lex_fail = self.compiler.compile_and_run("اقسم س ص\n= 10")
        self.assertEqual(lex_fail.failed_phase, "Lexical Analysis")
        self.assertIsNone(lex_fail.parse_result)

        syn_fail = self.compiler.compile_and_run("عرف س\n= 10")
        self.assertEqual(syn_fail.failed_phase, "Syntax Analysis")
        self.assertIsNone(syn_fail.semantic_result)

        sem_fail = self.compiler.compile_and_run("عرف س\nس = 10\nاطبع س\nاطبع ع\nانتهى")
        self.assertEqual(sem_fail.failed_phase, "Semantic Analysis")
        self.assertIsNone(sem_fail.ir_result)
        self.assertIsNone(sem_fail.execution_result)


if __name__ == "__main__":
    unittest.main()
