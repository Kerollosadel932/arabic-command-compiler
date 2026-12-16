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

    def _analyze(self, source: str):
        lex_res = self.lexer.tokenize(source)
        self.assertFalse(lex_res.has_errors)
        parse_res = self.parser.parse(lex_res.tokens)
        self.assertFalse(parse_res.has_errors)
        return self.analyzer.analyze(parse_res.program)

    def test_valid_program_passes_semantic_checks(self) -> None:
        source = "عرف س\nعرف ص\nس = 10\nص = 20\nاجمع س ص\nاطبع س\nانتهى"
        res = self._analyze(source)
        self.assertFalse(res.has_errors)
        self.assertTrue(res.symbol_table.is_declared("س"))
        self.assertTrue(res.symbol_table.is_initialized("س"))

    def test_printing_undeclared_variable(self) -> None:
        res = self._analyze("اطبع ع")
        self.assertTrue(res.has_errors)
        self.assertEqual(res.errors[0].message, "Semantic Error: Variable ع is not declared.")
        self.assertEqual(res.errors[0].line, 1)

    def test_assigning_to_undeclared_variable(self) -> None:
        res = self._analyze("س = 10")
        self.assertTrue(res.has_errors)
        self.assertIn("Variable س is not declared", res.errors[0].message)

    def test_using_uninitialized_variable_in_print_and_arithmetic(self) -> None:
        res = self._analyze("عرف س\nاطبع س")
        self.assertTrue(res.has_errors)
        self.assertIn("used before initialization", res.errors[0].message)

        res2 = self._analyze("عرف س\nعرف ص\nس = 5\nاجمع س ص")
        self.assertTrue(res2.has_errors)
        self.assertIn("Variable ص is used before initialization", res2.errors[0].message)

    def test_arithmetic_with_undeclared_variable(self) -> None:
        res = self._analyze("عرف س\nس = 5\nاطرح س ع")
        self.assertTrue(res.has_errors)
        self.assertIn("Variable ع is not declared", res.errors[0].message)

    def test_duplicate_declaration_detected(self) -> None:
        res = self._analyze("عرف س\nعرف س")
        self.assertTrue(res.has_errors)
        self.assertIn("already declared", res.errors[0].message)
        self.assertEqual(res.errors[0].line, 2)

    def test_symbol_table_operations(self) -> None:
        table = SymbolTable()
        table.declare("س", 1)
        self.assertTrue(table.is_declared("س"))
        self.assertFalse(table.is_initialized("س"))
        with self.assertRaises(ValueError):
            table.get_value("س")
        table.assign("س", 42)
        self.assertTrue(table.is_initialized("س"))
        self.assertEqual(table.get_value("س"), 42)


if __name__ == "__main__":
    unittest.main()
