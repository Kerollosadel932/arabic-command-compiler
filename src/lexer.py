"""Lexical Analyzer (Tokenizer) for the Arabic Command Compiler."""

from dataclasses import dataclass
from enum import Enum, auto
from typing import Dict, List, Optional, Tuple
import unicodedata

from src.errors import LexicalError


class TokenType(Enum):
    """Token kinds supported by the Arabic command language."""

    KEYWORD_DECLARE = auto()  # عرف
    KEYWORD_ADD = auto()      # اجمع
    KEYWORD_SUB = auto()      # اطرح
    KEYWORD_PRINT = auto()    # اطبع
    KEYWORD_END = auto()      # انتهى
    KEYWORD_IF = auto()       # لو
    KEYWORD_ELSE = auto()     # وإلا
    KEYWORD_END_IF = auto()   # نهاية
    IDENTIFIER = auto()       # Variable name (e.g., س, ص)
    NUMBER = auto()           # Integer literal (e.g., 10, -5)
    ASSIGN = auto()           # =
    PLUS = auto()             # +
    MINUS = auto()            # -
    STAR = auto()             # *
    SLASH = auto()            # /
    LPAREN = auto()           # (
    RPAREN = auto()           # )
    GT = auto()               # >
    LT = auto()               # <
    GE = auto()               # >=
    LE = auto()               # <=
    EQ = auto()               # ==
    NEQ = auto()              # !=
    NEWLINE = auto()          # Statement separator
    EOF = auto()              # End of input


KEYWORDS: Dict[str, TokenType] = {
    "عرف": TokenType.KEYWORD_DECLARE,
    "اجمع": TokenType.KEYWORD_ADD,
    "اطرح": TokenType.KEYWORD_SUB,
    "اطبع": TokenType.KEYWORD_PRINT,
    "انتهى": TokenType.KEYWORD_END,
    "لو": TokenType.KEYWORD_IF,
    "وإلا": TokenType.KEYWORD_ELSE,
    "نهاية": TokenType.KEYWORD_END_IF,
}

# Accept common hamza / ya spellings of commands (variable names are not folded).
_KEYWORD_ALIASES: Dict[str, str] = {
    "أجمع": "اجمع", "إجمع": "اجمع",
    "أطرح": "اطرح", "إطرح": "اطرح",
    "أطبع": "اطبع", "إطبع": "اطبع",
    "انتهي": "انتهى", "إنتهى": "انتهى", "إنتهي": "انتهى",
    "والا": "وإلا", "وإلا": "وإلا", "و إلا": "وإلا",
    "نهايه": "نهاية", "النهاية": "نهاية",
}

# Invisible direction marks that often come with text copied from Word or the web.
_BIDI_MARKS = frozenset("\u061c\u200e\u200f\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069")
# Harakat and tatweel: they change how a word looks, not which word it is.
_DECORATIONS = frozenset(chr(c) for c in range(0x064B, 0x0660)) | {"\u0670", "\u0640"}
_STRIP_TABLE = {ord(c): None for c in _BIDI_MARKS | _DECORATIONS}

_DIGIT_TRANSLATION = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")

# After these tokens a '-' starts a negative literal, not a subtraction.
_OPERAND_PRECEDERS = frozenset(
    {
        TokenType.ASSIGN,
        TokenType.LPAREN,
        TokenType.PLUS,
        TokenType.MINUS,
        TokenType.STAR,
        TokenType.SLASH,
        TokenType.KEYWORD_ADD,
        TokenType.KEYWORD_SUB,
        TokenType.KEYWORD_PRINT,
    }
)


@dataclass(frozen=True)
class Token:
    """Represents one lexical token with 1-based source location."""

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
    """Result of lexical analysis."""

    tokens: List[Token]
    errors: List[LexicalError]
    raw_source: str

    @property
    def has_errors(self) -> bool:
        return len(self.errors) > 0


def _is_digit(ch: str) -> bool:
    """Return True for ASCII and Arabic-Indic decimal digits."""
    return ("0" <= ch <= "9") or ("\u0660" <= ch <= "\u0669") or ("\u06F0" <= ch <= "\u06F9")


def _is_identifier_start(ch: str) -> bool:
    """Return True if character can begin a word (command or variable)."""
    return ch == "_" or (ch.isalpha() and not _is_digit(ch))


def _is_identifier_part(ch: str) -> bool:
    """Return True if character can continue a word (command or variable)."""
    return ch == "_" or ch.isalpha() or _is_digit(ch)


def _canonical_word(word: str) -> str:
    """Normalize presentation forms and remove harakat, tatweel and direction marks."""
    return unicodedata.normalize("NFKC", word).translate(_STRIP_TABLE)


class Lexer:
    """Tokenizes UTF-8 Arabic command source without mutating raw input."""

    def tokenize(self, source: str) -> LexerResult:
        """Scan multiline source text into tokens and collect lexical errors."""
        raw_source = source
        clean_source = source.lstrip("\ufeff")
        tokens: List[Token] = []
        errors: List[LexicalError] = []

        lines = clean_source.splitlines()
        for line_num, raw_line in enumerate(lines, start=1):
            line_tokens, line_errors = self._tokenize_line(raw_line, line_num)
            errors.extend(line_errors)
            if line_tokens and not line_errors:
                tokens.extend(line_tokens)
                tokens.append(Token(TokenType.NEWLINE, "\\n", line_num, len(raw_line) + 1))

        eof_line = len(lines) + 1 if lines else 1
        tokens.append(Token(TokenType.EOF, "", eof_line, 1))
        return LexerResult(tokens=tokens, errors=errors, raw_source=raw_source)

    def _tokenize_line(
        self, raw_line: str, line_num: int
    ) -> Tuple[List[Token], List[LexicalError]]:
        """Tokenize a single source line and flag unknown leading command words."""
        raw_tokens: List[Token] = []
        errors: List[LexicalError] = []
        length = len(raw_line)
        pos = 0

        while pos < length:
            ch = raw_line[pos]

            if ch.isspace() or ch in _BIDI_MARKS:
                pos += 1
                continue

            if ch == "#":
                break

            col = pos + 1
            prev = raw_tokens[-1] if raw_tokens else None
            starts_operand = prev is None or prev.type in _OPERAND_PRECEDERS

            if ch == "=":
                if pos + 1 < length and raw_line[pos + 1] == "=":
                    raw_tokens.append(Token(TokenType.EQ, "==", line_num, col))
                    pos += 2
                else:
                    raw_tokens.append(Token(TokenType.ASSIGN, "=", line_num, col))
                    pos += 1
                continue

            if ch == ">" or ch == "<":
                if pos + 1 < length and raw_line[pos + 1] == "=":
                    kind = TokenType.GE if ch == ">" else TokenType.LE
                    raw_tokens.append(Token(kind, ch + "=", line_num, col))
                    pos += 2
                else:
                    kind = TokenType.GT if ch == ">" else TokenType.LT
                    raw_tokens.append(Token(kind, ch, line_num, col))
                    pos += 1
                continue

            if ch == "!":
                if pos + 1 < length and raw_line[pos + 1] == "=":
                    raw_tokens.append(Token(TokenType.NEQ, "!=", line_num, col))
                    pos += 2
                else:
                    errors.append(
                        LexicalError(
                            "Lexical Error: Unexpected character '!'",
                            line=line_num,
                            column=col,
                        )
                    )
                    pos += 1
                continue

            if ch == "+":
                raw_tokens.append(Token(TokenType.PLUS, "+", line_num, col))
                pos += 1
                continue

            if ch == "-" and not (
                starts_operand and pos + 1 < length and _is_digit(raw_line[pos + 1])
            ):
                raw_tokens.append(Token(TokenType.MINUS, "-", line_num, col))
                pos += 1
                continue

            if ch == "*":
                raw_tokens.append(Token(TokenType.STAR, "*", line_num, col))
                pos += 1
                continue

            if ch == "/":
                raw_tokens.append(Token(TokenType.SLASH, "/", line_num, col))
                pos += 1
                continue

            if ch == "(":
                raw_tokens.append(Token(TokenType.LPAREN, "(", line_num, col))
                pos += 1
                continue

            if ch == ")":
                raw_tokens.append(Token(TokenType.RPAREN, ")", line_num, col))
                pos += 1
                continue

            if _is_digit(ch) or (
                ch == "-"
                and starts_operand
                and pos + 1 < length
                and _is_digit(raw_line[pos + 1])
            ):
                start = pos
                if ch == "-":
                    pos += 1
                while pos < length and _is_digit(raw_line[pos]):
                    pos += 1

                if pos < length and raw_line[pos] == ".":
                    end = pos + 1
                    while end < length and not raw_line[end].isspace():
                        end += 1
                    bad = raw_line[start:end]
                    errors.append(
                        LexicalError(
                            f"Lexical Error: Invalid integer literal '{bad}'",
                            line=line_num,
                            column=col,
                        )
                    )
                    pos = end
                    continue

                if pos < length and _is_identifier_part(raw_line[pos]):
                    end = pos
                    while end < length and _is_identifier_part(raw_line[end]):
                        end += 1
                    bad = raw_line[start:end]
                    errors.append(
                        LexicalError(
                            f"Lexical Error: Invalid token '{bad}'",
                            line=line_num,
                            column=col,
                        )
                    )
                    pos = end
                    continue

                lexeme = raw_line[start:pos]
                normalized = lexeme.translate(_DIGIT_TRANSLATION)
                try:
                    value = int(normalized)
                except ValueError:  # Python limits the length of integer strings
                    errors.append(
                        LexicalError(
                            "Lexical Error: Integer literal is too long",
                            line=line_num,
                            column=col,
                        )
                    )
                    continue
                raw_tokens.append(
                    Token(TokenType.NUMBER, lexeme, line_num, col, value=value)
                )
                continue

            if _is_identifier_start(ch):
                start = pos
                while pos < length and (
                    _is_identifier_part(raw_line[pos])
                    or raw_line[pos] in _DECORATIONS
                    or raw_line[pos] in _BIDI_MARKS
                ):
                    pos += 1
                word = _canonical_word(raw_line[start:pos])
                if not word:  # e.g. a tatweel on its own
                    errors.append(
                        LexicalError(
                            f"Lexical Error: Invalid token '{raw_line[start:pos]}'",
                            line=line_num,
                            column=col,
                        )
                    )
                    continue
                word = _KEYWORD_ALIASES.get(word, word)
                token_type = KEYWORDS.get(word, TokenType.IDENTIFIER)
                raw_tokens.append(Token(token_type, word, line_num, col))
                continue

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
