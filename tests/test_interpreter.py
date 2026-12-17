"""Unit tests for the Interpreter / Execution Engine."""

import unittest

from src.ast_nodes import AssignNode, DeclareNode, PrintNode, Program
from src.errors import InterpreterError
from src.interpreter import Interpreter
from src.lexer import Lexer
from src.parser import Parser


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

    def test_spec_example_program_outputs_30(self) -> None:
        source = (
            "عرف س\n"
            "عرف ص\n"
            "س = 10\n"
            "ص = 20\n"
            "اجمع س ص\n"
            "اطبع س\n"
            "انتهى"
        )
        res = self._run(source)
        self.assertTrue(res.halted)
        self.assertEqual(res.outputs, ["30"])
        self.assertEqual(res.printed_values, [("س", 30)])
        self.assertEqual(res.symbol_table.get_value("س"), 30)
        self.assertEqual(res.symbol_table.get_value("ص"), 20)

    def test_subtraction_stores_result_in_first_operand(self) -> None:
        source = "عرف س\nعرف ص\nس = 50\nص = 18\nاطرح س ص\nاطبع س\nانتهى"
        res = self._run(source)
        self.assertEqual(res.outputs, ["32"])
        self.assertEqual(res.symbol_table.get_value("س"), 32)

    def test_stops_execution_at_end_command(self) -> None:
        source = "عرف س\nس = 10\nاطبع س\nانتهى\nس = 99\nاطبع س"
        res = self._run(source)
        self.assertTrue(res.halted)
        self.assertEqual(res.outputs, ["10"])
        self.assertEqual(res.symbol_table.get_value("س"), 10)

    def test_runtime_guards(self) -> None:
        with self.assertRaises(InterpreterError):
            self.interpreter.execute(Program(statements=[PrintNode(variable="ع", line=1)]))
        with self.assertRaises(InterpreterError):
            self.interpreter.execute(
                Program(statements=[DeclareNode(variable="س", line=1), PrintNode(variable="س", line=2)])
            )
        with self.assertRaises(InterpreterError):
            self.interpreter.execute(Program(statements=[AssignNode(variable="س", value=5, line=1)]))


if __name__ == "__main__":
    unittest.main()
