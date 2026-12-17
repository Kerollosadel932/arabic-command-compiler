"""Unit tests for the Syntax Analyzer (Parser) and AST nodes."""

import unittest

from src.ast_nodes import (
    AssignNode,
    BinaryOpNode,
    DeclareNode,
    EndNode,
    PrintNode,
)
from src.lexer import Lexer
from src.parser import Parser


class TestParser(unittest.TestCase):
    def setUp(self) -> None:
        self.lexer = Lexer()
        self.parser = Parser()

    def _parse(self, source: str):
        lex_res = self.lexer.tokenize(source)
        self.assertFalse(lex_res.has_errors, f"Unexpected lexical errors: {lex_res.errors}")
        return self.parser.parse(lex_res.tokens)

    def test_builds_ast_for_all_valid_commands(self) -> None:
        source = (
            "عرف س\n"
            "عرف ص\n"
            "س = 10\n"
            "ص = 20\n"
            "اجمع س ص\n"
            "اطرح س ص\n"
            "اطبع س\n"
            "انتهى"
        )
        res = self._parse(source)
        self.assertFalse(res.has_errors)
        stmts = res.program.statements
        self.assertEqual(len(stmts), 8)
        self.assertIsInstance(stmts[0], DeclareNode)
        self.assertIsInstance(stmts[2], AssignNode)
        self.assertIsInstance(stmts[4], BinaryOpNode)
        self.assertEqual((stmts[4].operation, stmts[4].left, stmts[4].right), ("ADD", "س", "ص"))
        self.assertIsInstance(stmts[5], BinaryOpNode)
        self.assertEqual((stmts[5].operation, stmts[5].left, stmts[5].right), ("SUB", "س", "ص"))
        self.assertIsInstance(stmts[6], PrintNode)
        self.assertIsInstance(stmts[7], EndNode)

    def test_invalid_assignments(self) -> None:
        for bad in ("= 10", "10 = س", "س =", "س 10 =", "س = ص", "س = 10 20"):
            with self.subTest(bad=bad):
                res = self._parse(bad)
                self.assertTrue(res.has_errors)
                self.assertIn("Invalid Assignment Statement", res.errors[0].message)

    def test_missing_operands(self) -> None:
        for cmd in ("عرف", "اطبع", "اجمع س", "اطرح س"):
            with self.subTest(cmd=cmd):
                res = self._parse(cmd)
                self.assertTrue(res.has_errors)
                self.assertIn("Missing operand", res.errors[0].message)

    def test_incorrect_number_of_arguments(self) -> None:
        for cmd in ("عرف س ص", "اطبع س ص", "اجمع س ص ع", "اطرح س ص ع"):
            with self.subTest(cmd=cmd):
                res = self._parse(cmd)
                self.assertTrue(res.has_errors)
                self.assertIn("Incorrect number of arguments", res.errors[0].message)

    def test_invalid_syntax_and_invalid_program_termination(self) -> None:
        for bad in ("عرف 10", "اطبع 10", "اجمع 10 ص", "اطرح س 20"):
            with self.subTest(bad=bad):
                res = self._parse(bad)
                self.assertTrue(res.has_errors)

        end_err = self._parse("انتهى س")
        self.assertTrue(end_err.has_errors)
        self.assertIn("Invalid program termination", end_err.errors[0].message)


if __name__ == "__main__":
    unittest.main()
