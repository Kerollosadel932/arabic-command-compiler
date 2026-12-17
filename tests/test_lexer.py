"""Unit tests for the Lexical Analyzer."""

import unittest

from src.lexer import Lexer, TokenType


class TestLexer(unittest.TestCase):
    def setUp(self) -> None:
        self.lexer = Lexer()

    def test_recognizes_all_arabic_commands_and_preserves_raw_source(self) -> None:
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
        self.assertEqual(result.raw_source, source)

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
        self.assertEqual(
            [tok.value for tok in result.tokens if tok.type == TokenType.NUMBER],
            [10, -5],
        )

    def test_recognizes_presentation_form_commands_as_standard_tokens(self) -> None:
        standard = self.lexer.tokenize("عرف س\nس = 10\nانتهى")
        presentation = self.lexer.tokenize("ﻋﺮﻑ ﺱ\nﺱ = 10\nﺍﻧﺘﻬﻰ")
        self.assertFalse(presentation.has_errors)
        self.assertEqual(presentation.raw_source, "ﻋﺮﻑ ﺱ\nﺱ = 10\nﺍﻧﺘﻬﻰ")
        self.assertEqual(
            [(t.type, t.lexeme, t.value) for t in presentation.tokens],
            [(t.type, t.lexeme, t.value) for t in standard.tokens],
        )

    def test_supports_arabic_indic_digits_and_utf8_bom(self) -> None:
        result = self.lexer.tokenize("\ufeffعرف س\nس = ٢٥")
        self.assertFalse(result.has_errors)
        nums = [tok.value for tok in result.tokens if tok.type == TokenType.NUMBER]
        self.assertEqual(nums, [25])

    def test_unknown_command_error_identifies_line(self) -> None:
        result = self.lexer.tokenize("# تعليق\nاقسم س ص")
        self.assertTrue(result.has_errors)
        self.assertEqual(result.errors[0].line, 2)
        self.assertIn("Lexical Error: Unknown Command 'اقسم'", result.errors[0].message)

    def test_unexpected_character_and_float_literal(self) -> None:
        res1 = self.lexer.tokenize("س @ 10")
        self.assertTrue(res1.has_errors)
        self.assertIn("Unexpected character '@'", res1.errors[0].message)

        res2 = self.lexer.tokenize("س = 10.5")
        self.assertTrue(res2.has_errors)
        self.assertIn("Invalid integer literal '10.5'", res2.errors[0].message)


class TestLexerSpellingVariants(unittest.TestCase):
    def _words(self, source):
        result = Lexer().tokenize(source)
        self.assertFalse(result.has_errors, result.errors)
        return [t.lexeme for t in result.tokens if t.lexeme not in ("", "\\n")]

    def test_harakat_tatweel_and_direction_marks_are_ignored(self):
        self.assertEqual(self._words("\u200fعـرّف مَجموع\u200f"), ["عرف", "مجموع"])

    def test_common_keyword_spellings(self):
        self.assertEqual(self._words("إطبع أ"), ["اطبع", "أ"])
        self.assertEqual(self._words("انتهي"), ["انتهى"])

    def test_too_long_number_is_a_lexical_error(self):
        self.assertTrue(Lexer().tokenize("س = " + "9" * 5000).has_errors)


if __name__ == "__main__":
    unittest.main()
