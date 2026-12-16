"""Syntax Analyzer (Parser) and AST definitions for the Arabic Command Compiler."""

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple, Union

from src.errors import CompilerSyntaxError
from src.lexer import Token, TokenType


@dataclass(frozen=True)
class DeclareStmt:
    """AST node for variable declaration: عرف <var>."""

    variable: str
    line: int


@dataclass(frozen=True)
class AssignStmt:
    """AST node for integer assignment: <var> = <int>."""

    variable: str
    value: int
    line: int


@dataclass(frozen=True)
class BinaryOpStmt:
    """AST node for two-variable arithmetic commands: اجمع/اطرح <var1> <var2>."""

    operation: str  # "ADD" or "SUB"
    command_lexeme: str
    left: str
    right: str
    line: int


@dataclass(frozen=True)
class PrintStmt:
    """AST node for print command: اطبع <var>."""

    variable: str
    line: int


@dataclass(frozen=True)
class EndStmt:
    """AST node for program termination command: انتهى."""

    line: int


Statement = Union[DeclareStmt, AssignStmt, BinaryOpStmt, PrintStmt, EndStmt]


@dataclass
class Program:
    """Root AST node containing parsed statements in source order."""

    statements: List[Statement]


@dataclass
class ParseResult:
    """Container for syntax analysis output."""

    program: Program
    errors: List[CompilerSyntaxError]

    @property
    def has_errors(self) -> bool:
        return len(self.errors) > 0


_BINARY_OPS: Dict[TokenType, str] = {
    TokenType.KEYWORD_ADD: "ADD",
    TokenType.KEYWORD_SUB: "SUB",
}


class Parser:
    """Validates token grammar per statement line and builds an AST."""

    def parse(self, tokens: List[Token]) -> ParseResult:
        """Parse a token stream into a Program AST and collect syntax errors."""
        statements: List[Statement] = []
        errors: List[CompilerSyntaxError] = []

        for line_tokens in self._split_lines(tokens):
            stmt, error = self._parse_statement(line_tokens)
            if error is not None:
                errors.append(error)
            elif stmt is not None:
                statements.append(stmt)

        return ParseResult(program=Program(statements=statements), errors=errors)

    @staticmethod
    def _split_lines(tokens: List[Token]) -> List[List[Token]]:
        """Group tokens by statement line, excluding NEWLINE and EOF markers."""
        lines: List[List[Token]] = []
        current: List[Token] = []
        for token in tokens:
            if token.type in (TokenType.NEWLINE, TokenType.EOF):
                if current:
                    lines.append(current)
                    current = []
                if token.type == TokenType.EOF:
                    break
            else:
                current.append(token)
        if current:
            lines.append(current)
        return lines

    def _parse_statement(
        self, line_tokens: List[Token]
    ) -> Tuple[Optional[Statement], Optional[CompilerSyntaxError]]:
        """Parse a single line of tokens according to the language grammar."""
        first = line_tokens[0]

        if first.type == TokenType.KEYWORD_DECLARE:
            return self._parse_single_var_command(line_tokens, is_print=False)

        if first.type == TokenType.KEYWORD_PRINT:
            return self._parse_single_var_command(line_tokens, is_print=True)

        if first.type in _BINARY_OPS:
            return self._parse_binary_command(line_tokens)

        if first.type == TokenType.KEYWORD_END:
            return self._parse_end_command(line_tokens)

        # Any statement starting with IDENTIFIER, ASSIGN, or NUMBER is treated as an assignment attempt
        if first.type in (TokenType.IDENTIFIER, TokenType.ASSIGN, TokenType.NUMBER):
            return self._parse_assignment(line_tokens)

        return None, CompilerSyntaxError(
            f"Syntax Error: Unexpected token '{first.lexeme}'",
            line=first.line,
            column=first.column,
        )

    @staticmethod
    def _parse_single_var_command(
        line_tokens: List[Token], *, is_print: bool
    ) -> Tuple[Optional[Statement], Optional[CompilerSyntaxError]]:
        """Parse 'عرف <var>' or 'اطبع <var>'."""
        cmd = line_tokens[0]
        action = "print" if is_print else "declaration"

        if len(line_tokens) < 2:
            return None, CompilerSyntaxError(
                f"Syntax Error: Expected variable name after '{cmd.lexeme}'",
                line=cmd.line,
                column=cmd.column,
            )

        operand = line_tokens[1]
        if operand.type != TokenType.IDENTIFIER:
            return None, CompilerSyntaxError(
                f"Syntax Error: Expected variable name after '{cmd.lexeme}', got '{operand.lexeme}'",
                line=operand.line,
                column=operand.column,
            )

        if len(line_tokens) > 2:
            extra = line_tokens[2]
            return None, CompilerSyntaxError(
                f"Syntax Error: Unexpected token '{extra.lexeme}' in {action} statement",
                line=extra.line,
                column=extra.column,
            )

        stmt: Statement = (
            PrintStmt(variable=operand.lexeme, line=cmd.line)
            if is_print
            else DeclareStmt(variable=operand.lexeme, line=cmd.line)
        )
        return stmt, None

    @staticmethod
    def _parse_binary_command(
        line_tokens: List[Token],
    ) -> Tuple[Optional[BinaryOpStmt], Optional[CompilerSyntaxError]]:
        """Parse 'اجمع <var1> <var2>' or 'اطرح <var1> <var2>'."""
        cmd = line_tokens[0]
        op = _BINARY_OPS[cmd.type]

        if len(line_tokens) < 3:
            return None, CompilerSyntaxError(
                f"Syntax Error: Command '{cmd.lexeme}' requires two variable operands",
                line=cmd.line,
                column=cmd.column,
            )

        left, right = line_tokens[1], line_tokens[2]
        for operand in (left, right):
            if operand.type != TokenType.IDENTIFIER:
                return None, CompilerSyntaxError(
                    f"Syntax Error: Expected variable name in '{cmd.lexeme}' command, got '{operand.lexeme}'",
                    line=operand.line,
                    column=operand.column,
                )

        if len(line_tokens) > 3:
            extra = line_tokens[3]
            return None, CompilerSyntaxError(
                f"Syntax Error: Unexpected extra operand '{extra.lexeme}' in '{cmd.lexeme}' command",
                line=extra.line,
                column=extra.column,
            )

        return (
            BinaryOpStmt(
                operation=op,
                command_lexeme=cmd.lexeme,
                left=left.lexeme,
                right=right.lexeme,
                line=cmd.line,
            ),
            None,
        )

    @staticmethod
    def _parse_end_command(
        line_tokens: List[Token],
    ) -> Tuple[Optional[EndStmt], Optional[CompilerSyntaxError]]:
        """Parse 'انتهى' (must take no operands)."""
        cmd = line_tokens[0]
        if len(line_tokens) > 1:
            extra = line_tokens[1]
            return None, CompilerSyntaxError(
                f"Syntax Error: Unexpected token '{extra.lexeme}' after '{cmd.lexeme}'",
                line=extra.line,
                column=extra.column,
            )
        return EndStmt(line=cmd.line), None

    @staticmethod
    def _parse_assignment(
        line_tokens: List[Token],
    ) -> Tuple[Optional[AssignStmt], Optional[CompilerSyntaxError]]:
        """Parse '<var> = <int>'."""
        first = line_tokens[0]
        if (
            len(line_tokens) == 3
            and line_tokens[0].type == TokenType.IDENTIFIER
            and line_tokens[1].type == TokenType.ASSIGN
            and line_tokens[2].type == TokenType.NUMBER
            and line_tokens[2].value is not None
        ):
            return (
                AssignStmt(
                    variable=line_tokens[0].lexeme,
                    value=line_tokens[2].value,
                    line=first.line,
                ),
                None,
            )

        return None, CompilerSyntaxError(
            "Syntax Error: Invalid Assignment Statement (expected '<variable> = <integer>')",
            line=first.line,
            column=first.column,
        )
