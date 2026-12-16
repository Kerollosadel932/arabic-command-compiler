"""Lexical Analyzer (Tokenizer) for the Arabic Command Compiler."""

from dataclasses import dataclass
from enum import Enum, auto
from typing import Dict, List, Optional, Tuple
import unicodedata

from src.errors import LexicalError


class TokenType(Enum):
    """Supported token types in the Arabic command language."""

    KEYWORD_DECLARE = auto()  # عرف
    KEYWORD_ADD = auto()      # اجمع
    KEYWORD_SUB = auto()      # اطرح
    KEYWORD_PRINT = auto()    # اطبع
    KEYWORD_END = auto()      # انتهى
    IDENTIFIER = auto()       # Variable name (e.g., س, ص)
    NUMBER = auto()           # Integer literal (e.g., 10, -5)
    ASSIGN = auto()           # =
    NEWLINE = auto()          # End of line
    EOF = auto()              # End of file


KEYWORDS: Dict[str, TokenType] = {
    "عرف": TokenType.KEYWORD_DECLARE,
    "اجمع": TokenType.KEYWORD_ADD,
    "اطرح": TokenType.KEYWORD_SUB,
    "اطبع": TokenType.KEYWORD_PRINT,
    "انتهى": TokenType.KEYWORD_END,
}

# Map Arabic-Indic and Extended Arabic-Indic digits to ASCII digits
_DIGIT_TRANSLATION = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")


@dataclass(frozen=True)
class Token:
    """Represents a single lexical token with source location metadata."""

    type: TokenType
    lexeme: str
    line: int
    column: int
    value: Optional[int] = None

    def __repr__(self) -> str:
        if self.value is not None:
            return f"Token({self.type.name}, {self.lexeme!r}, value={self.value}, line={self.line})"
        return f"Token({self.type.name}, {self.lexeme!r}, line={self.line})"


@dataclass
class LexerResult:
    """Container for lexical analysis output."""

    tokens: List[Token]
    errors: List[LexicalError]

    @property
    def has_errors(self) -> bool:
        return len(self.errors) > 0


def _is_digit(ch: str) -> bool:
    """Return True for ASCII or Arabic-Indic decimal digits."""
    return ("0" <= ch <= "9") or ("\u0660" <= ch <= "\u0669") or ("\u06F0" <= ch <= "\u06F9")


def _is_identifier_start(ch: str) -> bool:
    """Return True if character can begin an identifier or command word."""
    return ch == "_" or (ch.isalpha() and not _is_digit(ch))


def _is_identifier_part(ch: str) -> bool:
    """Return True if character can continue an identifier or command word."""
    return ch == "_" or ch.isalpha() or _is_digit(ch)


class Lexer:
    """Scans Arabic command source text into a stream of tokens."""

    def tokenize(self, source: str) -> LexerResult:
        """Tokenize multiline Arabic source code and collect any lexical errors."""
        source = unicodedata.normalize("NFKC", source).lstrip("\ufeff")
        tokens: List[Token] = []
        errors: List[LexicalError] = []

        lines = source.splitlines()
        for line_num, raw_line in enumerate(lines, start=1):
            line_tokens, line_errors = self._tokenize_line(raw_line, line_num)
            errors.extend(line_errors)
            if line_tokens and not line_errors:
                tokens.extend(line_tokens)
                tokens.append(Token(TokenType.NEWLINE, "\\n", line_num, len(raw_line) + 1))

        eof_line = len(lines) + 1 if lines else 1
        tokens.append(Token(TokenType.EOF, "", eof_line, 1))
        return LexerResult(tokens=tokens, errors=errors)

    def _tokenize_line(
        self, raw_line: str, line_num: int
    ) -> Tuple[List[Token], List[LexicalError]]:
        """Tokenize a single source line and validate leading command words."""
        raw_tokens: List[Token] = []
        errors: List[LexicalError] = []
        length = len(raw_line)
        pos = 0

        while pos < length:
            ch = raw_line[pos]

            # Skip whitespace
            if ch.isspace():
                pos += 1
                continue

            # Skip single-line comments starting with '#'
            if ch == "#":
                break

            col = pos + 1

            # Assignment operator
            if ch == "=":
                raw_tokens.append(Token(TokenType.ASSIGN, "=", line_num, col))
                pos += 1
                continue

            # Integer literal (optional leading '-' directly followed by digits)
            if _is_digit(ch) or (ch == "-" and pos + 1 < length and _is_digit(raw_line[pos + 1])):
                start = pos
                if ch == "-":
                    pos += 1
                while pos < length and _is_digit(raw_line[pos]):
                    pos += 1

                # Reject malformed numbers such as 10.5 or 10س
                if pos < length and raw_line[pos] == ".":
                    err_end = pos + 1
                    while err_end < length and not raw_line[err_end].isspace():
                        err_end += 1
                    bad_lexeme = raw_line[start:err_end]
                    errors.append(
                        LexicalError(
                            f"Lexical Error: Invalid integer literal '{bad_lexeme}'",
                            line=line_num,
                            column=col,
                        )
                    )
                    pos = err_end
                    continue

                if pos < length and _is_identifier_part(raw_line[pos]):
                    err_end = pos
                    while err_end < length and _is_identifier_part(raw_line[err_end]):
                        err_end += 1
                    bad_lexeme = raw_line[start:err_end]
                    errors.append(
                        LexicalError(
                            f"Lexical Error: Invalid token '{bad_lexeme}'",
                            line=line_num,
                            column=col,
                        )
                    )
                    pos = err_end
                    continue

                lexeme = raw_line[start:pos]
                normalized = lexeme.translate(_DIGIT_TRANSLATION)
                raw_tokens.append(
                    Token(TokenType.NUMBER, lexeme, line_num, col, value=int(normalized))
                )
                continue

            # Word: keyword or identifier
            if _is_identifier_start(ch):
                start = pos
                while pos < length and _is_identifier_part(raw_line[pos]):
                    pos += 1
                lexeme = raw_line[start:pos]
                token_type = KEYWORDS.get(lexeme, TokenType.IDENTIFIER)
                raw_tokens.append(Token(token_type, lexeme, line_num, col))
                continue

            # Unrecognized character
            errors.append(
                LexicalError(
                    f"Lexical Error: Unexpected character '{ch}'",
                    line=line_num,
                    column=col,
                )
            )
            pos += 1

        if errors or not raw_tokens:
            return raw_tokens, errors

        # Command-word validation:
        # Any non-assignment line starting with a word must start with a valid keyword.
        first = raw_tokens[0]
        has_assign = any(tok.type == TokenType.ASSIGN for tok in raw_tokens)
        if first.type == TokenType.IDENTIFIER and not has_assign:
            errors.append(
                LexicalError(
                    f"Lexical Error: Unknown Command '{first.lexeme}'",
                    line=first.line,
                    column=first.column,
                )
            )

        return raw_tokens, errors
