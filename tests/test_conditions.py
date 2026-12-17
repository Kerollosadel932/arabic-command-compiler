"""Unit tests for 'لو' conditional blocks."""

import unittest

from src.ast_nodes import IfNode, PrintNode
from src.compiler import ArabicCommandCompiler
from src.lexer import Lexer
from src.parser import Parser


class TestConditions(unittest.TestCase):
    def setUp(self) -> None:
        self.lexer = Lexer()
        self.parser = Parser()
        self.compiler = ArabicCommandCompiler()

    def _parse(self, source: str):
        lex_res = self.lexer.tokenize(source)
        self.assertFalse(lex_res.has_errors, f"Unexpected lexical errors: {lex_res.errors}")
        return self.parser.parse(lex_res.tokens)

    def test_if_without_else(self) -> None:
        res = self._parse("عرف س\nس = 5\nلو س > 3\nاطبع س\nنهاية\nانتهى")
        self.assertFalse(res.has_errors)
        stmt = res.program.statements[2]
        self.assertIsInstance(stmt, IfNode)
        self.assertEqual(stmt.condition.operation, "GT")
        self.assertEqual(len(stmt.then_body), 1)
        self.assertIsInstance(stmt.then_body[0], PrintNode)
        self.assertEqual(stmt.else_body, [])
        self.assertEqual(len(res.program.statements), 4)

    def test_if_else(self) -> None:
        res = self._parse(
            "عرف س\nعرف ص\nس = 5\nص = 1\nلو س > 3\nاطبع س\nوإلا\nاطبع ص\nنهاية\nانتهى"
        )
        self.assertFalse(res.has_errors)
        stmt = res.program.statements[4]
        self.assertIsInstance(stmt, IfNode)
        self.assertEqual(len(stmt.then_body), 1)
        self.assertEqual(len(stmt.else_body), 1)

    def test_nested_if(self) -> None:
        source = (
            "عرف س\nس = 7\nلو س > 5\nلو س > 6\nاطبع س\nنهاية\nوإلا\nس = 0\nنهاية\nانتهى"
        )
        res = self._parse(source)
        self.assertFalse(res.has_errors)
        outer = res.program.statements[2]
        self.assertIsInstance(outer, IfNode)
        self.assertIsInstance(outer.then_body[0], IfNode)
        self.assertEqual(len(outer.else_body), 1)

    def test_all_comparison_operators(self) -> None:
        for symbol, expected in (
            (">", "GT"),
            ("<", "LT"),
            (">=", "GE"),
            ("<=", "LE"),
            ("==", "EQ"),
            ("!=", "NEQ"),
            ("=", "EQ"),
        ):
            with self.subTest(symbol=symbol):
                res = self._parse(f"عرف س\nس = 5\nلو س {symbol} 3\nاطبع س\nنهاية\nانتهى")
                self.assertFalse(res.has_errors)
                self.assertEqual(res.program.statements[2].condition.operation, expected)

    def test_expression_inside_condition(self) -> None:
        res = self._parse(
            "عرف س\nعرف ص\nس = 5\nص = 2\nلو س + ص > 3\nاطبع س\nنهاية\nانتهى"
        )
        self.assertFalse(res.has_errors)
        condition = res.program.statements[4].condition
        self.assertEqual(condition.operation, "GT")
        self.assertEqual(condition.left.operation, "ADD")

    def test_missing_end_is_reported(self) -> None:
        res = self._parse("عرف س\nس = 5\nلو س > 3\nاطبع س")
        self.assertTrue(res.has_errors)
        self.assertIn("Missing 'نهاية'", res.errors[0].message)

    def test_stray_else_and_end_are_reported(self) -> None:
        for bad in ("وإلا", "نهاية"):
            with self.subTest(bad=bad):
                res = self._parse(bad)
                self.assertTrue(res.has_errors)
                self.assertIn("has no matching 'لو'", res.errors[0].message)

    def test_missing_comparison_is_reported(self) -> None:
        res = self._parse("لو س\nنهاية")
        self.assertTrue(res.has_errors)
        self.assertIn("needs a comparison", res.errors[0].message)

    def test_execution_takes_then_branch(self) -> None:
        result = self.compiler.compile_and_run(
            "عرف س\nس = 10\nلو س > 5\nاطبع س\nوإلا\nاطبع 0\nنهاية\nانتهى".replace(
                "اطبع 0", "س = 0"
            )
        )
        self.assertTrue(result.success)
        self.assertEqual(result.execution_result.outputs, ["10"])

    def test_execution_takes_else_branch(self) -> None:
        result = self.compiler.compile_and_run(
            "عرف س\nس = 2\nلو س > 5\nس = 100\nوإلا\nس = 7\nنهاية\nاطبع س\nانتهى"
        )
        self.assertTrue(result.success)
        self.assertEqual(result.execution_result.outputs, ["7"])

    def test_ir_contains_labels_and_jumps(self) -> None:
        result = self.compiler.compile_and_run(
            "عرف س\nس = 10\nلو س > 5\nاطبع س\nوإلا\nس = 0\nنهاية\nانتهى"
        )
        self.assertTrue(result.success)
        lines = result.ir_result.format_lines()
        self.assertIn("JGT L1, S, 5", lines)
        self.assertIn("JMP L2", lines)
        self.assertIn("L1:", lines)
        self.assertIn("L2:", lines)

    def test_end_inside_block_stops_execution(self) -> None:
        result = self.compiler.compile_and_run(
            "عرف س\nس = 10\nلو س > 5\nاطبع س\nانتهى\nنهاية\nاطبع س"
        )
        self.assertTrue(result.success)
        self.assertEqual(result.execution_result.outputs, ["10"])


if __name__ == "__main__":
    unittest.main()
