"""Unit tests for the Intermediate Code Generator."""

import unittest

from src.intermediate_code import IntermediateCodeGenerator, VariableMapper
from src.lexer import Lexer
from src.parser import Parser


class TestIntermediateCode(unittest.TestCase):
    def setUp(self) -> None:
        self.lexer = Lexer()
        self.parser = Parser()
        self.generator = IntermediateCodeGenerator()

    def test_generates_consistent_ir_for_full_program(self) -> None:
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
        lex_res = self.lexer.tokenize(source)
        parse_res = self.parser.parse(lex_res.tokens)
        ir_res = self.generator.generate(parse_res.program)

        self.assertEqual(
            ir_res.format_lines(),
            [
                "DECLARE S",
                "DECLARE SAD",
                "MOV S, 10",
                "MOV SAD, 20",
                "ADD S, SAD",
                "SUB S, SAD",
                "PRINT S",
                "END",
            ],
        )
        self.assertEqual(ir_res.variable_map, {"س": "S", "ص": "SAD"})

    def test_variable_mapper_prevents_collisions(self) -> None:
        mapper = VariableMapper()
        v1 = mapper.map_var("ا")
        v2 = mapper.map_var("أ")
        v3 = mapper.map_var("ص")
        v4 = mapper.map_var("ساد")
        self.assertNotEqual(v1, v2)
        self.assertNotEqual(v3, v4)
        self.assertEqual(mapper.map_var("ص"), v3)

    def test_ir_stops_at_end_command(self) -> None:
        source = "عرف س\nس = 10\nانتهى\nس = 99\nاطبع س"
        lex_res = self.lexer.tokenize(source)
        parse_res = self.parser.parse(lex_res.tokens)
        ir_res = self.generator.generate(parse_res.program)
        self.assertEqual(ir_res.format_lines(), ["DECLARE S", "MOV S, 10", "END"])


if __name__ == "__main__":
    unittest.main()
