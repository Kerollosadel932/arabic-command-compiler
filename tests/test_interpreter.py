"""Unit tests for the Interpreter / Execution Engine."""

import unittest

from src.errors import RuntimeExecutionError
from src.interpreter import Interpreter
from src.lexer import Lexer
from src.parser import AssignStmt, DeclareStmt, Parser, PrintStmt, Program


class TestInterpreter(unittest.TestCase):
    def setUp(self) -> None:
        self.lexer = Lexer()
        self.parser = Parser()
        self.interpreter = Interpreter()

    def _run(self, source: str):
        lex_res = self.lexer.tokenize(source)
        self.assertFalse(lex_res.has_errors)
        parse_res = self.parser.parse(lex_res.tokens)
        self.assertFalse(parse_res.has_errors)
        return self.interpreter.execute(parse_res.program)

    def test_declare_assign_add_print(self) -> None:
        source = (
            "عرف س\n"
            "عرف ص\n"
            "س = 10\n"
            "ص = 20\n"
            "اجمع س ص\n"
            "اطبع س\n"
            "اطبع ص\n"
            "انتهى"
        )
        exec_res = self._run(source)
        self.assertTrue(exec_res.halted)
        self.assertEqual(exec_res.symbol_table.get_value("س"), 30)
        self.assertEqual(exec_res.symbol_table.get_value("ص"), 20)
        self.assertEqual(exec_res.arithmetic_results, [("ADD", "س", 30)])
        self.assertEqual(exec_res.printed_values, [("س", 30), ("ص", 20)])

    def test_subtract_two_variables(self) -> None:
        source = (
            "عرف س\n"
            "عرف ص\n"
            "س = 50\n"
            "ص = 18\n"
            "اطرح س ص\n"
            "اطبع س\n"
            "انتهى"
        )
        exec_res = self._run(source)
        self.assertEqual(exec_res.symbol_table.get_value("س"), 32)
        self.assertEqual(exec_res.arithmetic_results, [("SUB", "س", 32)])
        self.assertEqual(exec_res.printed_values, [("س", 32)])

    def test_execution_stops_at_end_command(self) -> None:
        source = (
            "عرف س\n"
            "س = 10\n"
            "اطبع س\n"
            "انتهى\n"
            "س = 99\n"
            "اطبع س"
        )
        exec_res = self._run(source)
        self.assertTrue(exec_res.halted)
        self.assertEqual(exec_res.symbol_table.get_value("س"), 10)
        self.assertEqual(exec_res.printed_values, [("س", 10)])

    def test_direct_runtime_guards(self) -> None:
        unvalidated = Program(statements=[PrintStmt(variable="ع", line=1)])
        with self.assertRaises(RuntimeExecutionError):
            self.interpreter.execute(unvalidated)

        uninit = Program(
            statements=[DeclareStmt(variable="س", line=1), PrintStmt(variable="س", line=2)]
        )
        with self.assertRaises(RuntimeExecutionError):
            self.interpreter.execute(uninit)

        undecl_assign = Program(statements=[AssignStmt(variable="س", value=5, line=1)])
        with self.assertRaises(RuntimeExecutionError):
            self.interpreter.execute(undecl_assign)

    def test_variable_reassignment_and_self_arithmetic(self) -> None:
        source = (
            "عرف العدد\n"
            "العدد = 10\n"
            "العدد = 15\n"
            "اجمع العدد العدد\n"
            "اطبع العدد\n"
            "اطرح العدد العدد\n"
            "اطبع العدد\n"
            "انتهى"
        )
        exec_res = self._run(source)
        self.assertEqual(exec_res.printed_values, [("العدد", 30), ("العدد", 0)])
        self.assertEqual(exec_res.symbol_table.get_value("العدد"), 0)


if __name__ == "__main__":
    unittest.main()
