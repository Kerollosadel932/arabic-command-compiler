"""Unit tests for the Lexical Analyzer."""

import unittest

from src.lexer import Lexer, TokenType


class TestLexer(unittest.TestCase):
    def setUp(self) -> None:
        self.lexer = Lexer()

    def test_valid_tokens_for_all_commands(self) -> None:
        source = (
            "عرف س\n"
            "عرف ص\n"
            "س = 10\n"
            "ص = -5\n"
            "اجمع س ص\n"
            "اطرح س ص\n"
            "اطبع س\n"
            "انتهى"
        )
        result = self.lexer.tokenize(source)
        self.assertFalse(result.has_errors)

        types = [tok.type for tok in result.tokens if tok.type != TokenType.NEWLINE]
        self.assertEqual(
            types,
            [
                TokenType.KEYWORD_DECLARE,
                TokenType.IDENTIFIER,
                TokenType.KEYWORD_DECLARE,
                TokenType.IDENTIFIER,
                TokenType.IDENTIFIER,
                TokenType.ASSIGN,
                TokenType.NUMBER,
                TokenType.IDENTIFIER,
                TokenType.ASSIGN,
                TokenType.NUMBER,
                TokenType.KEYWORD_ADD,
                TokenType.IDENTIFIER,
                TokenType.IDENTIFIER,
                TokenType.KEYWORD_SUB,
                TokenType.IDENTIFIER,
                TokenType.IDENTIFIER,
                TokenType.KEYWORD_PRINT,
                TokenType.IDENTIFIER,
                TokenType.KEYWORD_END,
                TokenType.EOF,
            ],
        )

        numbers = [tok.value for tok in result.tokens if tok.type == TokenType.NUMBER]
        self.assertEqual(numbers, [10, -5])

    def test_arabic_indic_digits_are_parsed(self) -> None:
        result = self.lexer.tokenize("س = ٢٥")
        self.assertFalse(result.has_errors)
        num_tokens = [tok for tok in result.tokens if tok.type == TokenType.NUMBER]
        self.assertEqual(len(num_tokens), 1)
        self.assertEqual(num_tokens[0].value, 25)

    def test_unknown_command_raises_lexical_error(self) -> None:
        result = self.lexer.tokenize("اقسم س ص")
        self.assertTrue(result.has_errors)
        self.assertEqual(len(result.errors), 1)
        self.assertIn("Lexical Error: Unknown Command", result.errors[0].message)
        self.assertEqual(result.errors[0].line, 1)

    def test_unexpected_character_raises_lexical_error(self) -> None:
        result = self.lexer.tokenize("عرف س\nس @ 10")
        self.assertTrue(result.has_errors)
        self.assertEqual(result.errors[0].line, 2)
        self.assertIn("Unexpected character", result.errors[0].message)

    def test_float_literal_rejected(self) -> None:
        result = self.lexer.tokenize("س = 10.5")
        self.assertTrue(result.has_errors)
        self.assertIn("Invalid integer literal", result.errors[0].message)

    def test_comments_and_blank_lines_preserve_line_numbers(self) -> None:
        source = "# تعليق\n\nاقسم س ص"
        result = self.lexer.tokenize(source)
        self.assertTrue(result.has_errors)
        self.assertEqual(result.errors[0].line, 3)

    def test_utf8_bom_is_handled_gracefully(self) -> None:
        result = self.lexer.tokenize("\ufeffعرف س\nس = 10")
        self.assertFalse(result.has_errors)
        self.assertEqual(result.tokens[0].type, TokenType.KEYWORD_DECLARE)

    def test_presentation_forms_normalize_to_standard_arabic_tokens(self) -> None:
        normal = self.lexer.tokenize("عرف س\nس = 10\nانتهى")
        shaped = self.lexer.tokenize("ﻋﺮﻑ ﺱ\nﺱ = 10\nﺍﻧﺘﻬﻰ")
        self.assertFalse(shaped.has_errors)
        self.assertEqual(
            [(t.type, t.lexeme, t.value) for t in shaped.tokens],
            [(t.type, t.lexeme, t.value) for t in normal.tokens],
        )


if __name__ == "__main__":
    unittest.main()
