"""Unit tests for the Syntax Analyzer (Parser)."""

import unittest

from src.lexer import Lexer
from src.parser import (
    AssignStmt,
    BinaryOpStmt,
    DeclareStmt,
    EndStmt,
    Parser,
    PrintStmt,
)


class TestParser(unittest.TestCase):
    def setUp(self) -> None:
        self.lexer = Lexer()
        self.parser = Parser()

    def _parse(self, source: str):
        lex_res = self.lexer.tokenize(source)
        self.assertFalse(lex_res.has_errors, f"Unexpected lexical errors: {lex_res.errors}")
        return self.parser.parse(lex_res.tokens)

    def test_valid_program_ast(self) -> None:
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
        self.assertIsInstance(stmts[0], DeclareStmt)
        self.assertEqual(stmts[0].variable, "س")
        self.assertIsInstance(stmts[2], AssignStmt)
        self.assertEqual((stmts[2].variable, stmts[2].value), ("س", 10))
        self.assertIsInstance(stmts[4], BinaryOpStmt)
        self.assertEqual((stmts[4].operation, stmts[4].left, stmts[4].right), ("ADD", "س", "ص"))
        self.assertIsInstance(stmts[5], BinaryOpStmt)
        self.assertEqual((stmts[5].operation, stmts[5].left, stmts[5].right), ("SUB", "س", "ص"))
        self.assertIsInstance(stmts[6], PrintStmt)
        self.assertEqual(stmts[6].variable, "س")
        self.assertIsInstance(stmts[7], EndStmt)

    def test_invalid_assignment_statements(self) -> None:
        invalid_cases = [
            "= 10",
            "10 = س",
            "س =",
            "س 10 =",
            "س = ص",
            "س = 10 20",
        ]
        for case in invalid_cases:
            with self.subTest(case=case):
                res = self._parse(case)
                self.assertTrue(res.has_errors)
                self.assertIn("Syntax Error: Invalid Assignment Statement", res.errors[0].message)

    def test_missing_operands(self) -> None:
        for cmd in ("عرف", "اطبع", "اجمع س", "اطرح س"):
            with self.subTest(cmd=cmd):
                res = self._parse(cmd)
                self.assertTrue(res.has_errors)
                self.assertIn("Syntax Error:", res.errors[0].message)

    def test_invalid_command_structures(self) -> None:
        invalid_structures = [
            "عرف 10",
            "عرف س ص",
            "اطبع 10",
            "اطبع س ص",
            "اجمع 10 ص",
            "اطرح س 20",
            "اجمع س ص ع",
            "انتهى س",
        ]
        for case in invalid_structures:
            with self.subTest(case=case):
                res = self._parse(case)
                self.assertTrue(res.has_errors)
                self.assertIn("Syntax Error:", res.errors[0].message)


if __name__ == "__main__":
    unittest.main()
