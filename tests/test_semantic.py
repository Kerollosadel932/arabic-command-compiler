"""Unit tests for the Semantic Analyzer and Symbol Table."""

import unittest

from src.lexer import Lexer
from src.parser import Parser
from src.semantic_analyzer import SemanticAnalyzer
from src.symbol_table import SymbolTable


class TestSemanticAnalyzer(unittest.TestCase):
    def setUp(self) -> None:
        self.lexer = Lexer()
        self.parser = Parser()
        self.analyzer = SemanticAnalyzer()

    def _analyze(self, source: str, *, require_end: bool = False):
        lex_res = self.lexer.tokenize(source)
        self.assertFalse(lex_res.has_errors)
        parse_res = self.parser.parse(lex_res.tokens)
        self.assertFalse(parse_res.has_errors)
        return self.analyzer.analyze(parse_res.program, require_end=require_end)

    def test_valid_program_passes(self) -> None:
        res = self._analyze("عرف س\nعرف ص\nس = 10\nص = 20\nاجمع س ص\nاطبع س\nانتهى")
        self.assertFalse(res.has_errors)
        self.assertTrue(res.symbol_table.is_declared("س"))
        self.assertTrue(res.symbol_table.is_initialized("س"))

    def test_undeclared_variable_in_print_assign_and_arithmetic(self) -> None:
        res1 = self._analyze("اطبع ع")
        self.assertTrue(res1.has_errors)
        self.assertEqual(res1.errors[0].message, "Semantic Error: Variable ع is not declared.")
        self.assertEqual(res1.errors[0].line, 1)

        res2 = self._analyze("س = 10")
        self.assertTrue(res2.has_errors)
        self.assertIn("Variable س is not declared", res2.errors[0].message)

        res3 = self._analyze("عرف س\nس = 10\nاجمع س ص")
        self.assertTrue(res3.has_errors)
        self.assertIn("Variable ص is not declared", res3.errors[0].message)

    def test_uninitialized_variable_detected(self) -> None:
        res = self._analyze("عرف س\nاطبع س")
        self.assertTrue(res.has_errors)
        self.assertIn("used before initialization", res.errors[0].message)

        res2 = self._analyze("عرف س\nعرف ص\nس = 5\nاطرح س ص")
        self.assertTrue(res2.has_errors)
        self.assertIn("Variable ص is used before initialization", res2.errors[0].message)

    def test_duplicate_declaration_detected(self) -> None:
        res = self._analyze("عرف س\nعرف س")
        self.assertTrue(res.has_errors)
        self.assertIn("already declared", res.errors[0].message)
        self.assertEqual(res.errors[0].line, 2)

    def test_require_end_detects_missing_termination(self) -> None:
        res = self._analyze("عرف س\nس = 10\nاطبع س", require_end=True)
        self.assertTrue(res.has_errors)
        self.assertIn("Invalid program termination", res.errors[0].message)

    def test_symbol_table_operations(self) -> None:
        table = SymbolTable()
        table.declare("س", 1)
        self.assertTrue(table.is_declared("س"))
        self.assertFalse(table.is_initialized("س"))
        with self.assertRaises(ValueError):
            table.get_value("س")
        table.assign("س", 99)
        self.assertEqual(table.get_value("س"), 99)
        table.clear()
        self.assertFalse(table.is_declared("س"))


if __name__ == "__main__":
    unittest.main()
