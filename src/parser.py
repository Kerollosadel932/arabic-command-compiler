"""Syntax Analyzer (Parser) for the Arabic Command Compiler."""

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from src.ast_nodes import (
    ASTNode,
    AssignNode,
    BinaryOpNode,
    DeclareNode,
    EndNode,
    PrintNode,
    Program,
)
from src.errors import ParserSyntaxError
from src.lexer import Token, TokenType


@dataclass
class ParseResult:
    """Result of syntax analysis."""

    program: Program
    errors: List[ParserSyntaxError]

    @property
    def has_errors(self) -> bool:
        return len(self.errors) > 0


_BINARY_OPS: Dict[TokenType, str] = {
    TokenType.KEYWORD_ADD: "ADD",
    TokenType.KEYWORD_SUB: "SUB",
}


class Parser:
    """Validates grammar structure per line and builds an AST Program."""

    def parse(self, tokens: List[Token]) -> ParseResult:
        """Parse token stream into an AST Program and collect syntax errors."""
        statements: List[ASTNode] = []
        errors: List[ParserSyntaxError] = []

        for line_tokens in self._split_lines(tokens):
            node, error = self._parse_line(line_tokens)
            if error is not None:
                errors.append(error)
            elif node is not None:
                statements.append(node)

        return ParseResult(program=Program(statements=statements), errors=errors)

    @staticmethod
    def _split_lines(tokens: List[Token]) -> List[List[Token]]:
        """Group tokens by statement line, omitting NEWLINE and EOF markers."""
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

    def _parse_line(
        self, tokens: List[Token]
    ) -> Tuple[Optional[ASTNode], Optional[ParserSyntaxError]]:
        """Dispatch a single line of tokens to its grammar rule."""
        first = tokens[0]

        if first.type == TokenType.KEYWORD_DECLARE:
            return self._parse_single_var(tokens, is_print=False)
        if first.type == TokenType.KEYWORD_PRINT:
            return self._parse_single_var(tokens, is_print=True)
        if first.type in _BINARY_OPS:
            return self._parse_binary(tokens)
        if first.type == TokenType.KEYWORD_END:
            return self._parse_end(tokens)
        if first.type in (TokenType.IDENTIFIER, TokenType.ASSIGN, TokenType.NUMBER):
            return self._parse_assignment(tokens)

        return None, ParserSyntaxError(
            f"Syntax Error: Unexpected token '{first.lexeme}'",
            line=first.line,
            column=first.column,
        )

    @staticmethod
    def _parse_single_var(
        tokens: List[Token], *, is_print: bool
    ) -> Tuple[Optional[ASTNode], Optional[ParserSyntaxError]]:
        """Parse 'عرف <var>' or 'اطبع <var>'."""
        cmd = tokens[0]
        if len(tokens) < 2:
            return None, ParserSyntaxError(
                f"Syntax Error: Missing operand; expected variable name after '{cmd.lexeme}'",
                line=cmd.line,
                column=cmd.column,
            )

        operand = tokens[1]
        if operand.type != TokenType.IDENTIFIER:
            return None, ParserSyntaxError(
                f"Syntax Error: Expected variable name after '{cmd.lexeme}', got '{operand.lexeme}'",
                line=operand.line,
                column=operand.column,
            )

        if len(tokens) > 2:
            extra = tokens[2]
            return None, ParserSyntaxError(
                f"Syntax Error: Incorrect number of arguments for '{cmd.lexeme}'; "
                f"unexpected '{extra.lexeme}'",
                line=extra.line,
                column=extra.column,
            )

        node: ASTNode = (
            PrintNode(variable=operand.lexeme, line=cmd.line)
            if is_print
            else DeclareNode(variable=operand.lexeme, line=cmd.line)
        )
        return node, None

    @staticmethod
    def _parse_binary(
        tokens: List[Token],
    ) -> Tuple[Optional[BinaryOpNode], Optional[ParserSyntaxError]]:
        """Parse 'اجمع <var1> <var2>' or 'اطرح <var1> <var2>'."""
        cmd = tokens[0]
        op = _BINARY_OPS[cmd.type]

        if len(tokens) < 3:
            return None, ParserSyntaxError(
                f"Syntax Error: Missing operands; '{cmd.lexeme}' requires two variables",
                line=cmd.line,
                column=cmd.column,
            )

        left, right = tokens[1], tokens[2]
        for operand in (left, right):
            if operand.type != TokenType.IDENTIFIER:
                return None, ParserSyntaxError(
                    f"Syntax Error: Expected variable name in '{cmd.lexeme}', got '{operand.lexeme}'",
                    line=operand.line,
                    column=operand.column,
                )

        if len(tokens) > 3:
            extra = tokens[3]
            return None, ParserSyntaxError(
                f"Syntax Error: Incorrect number of arguments for '{cmd.lexeme}'; "
                f"unexpected '{extra.lexeme}'",
                line=extra.line,
                column=extra.column,
            )

        return (
            BinaryOpNode(
                operation=op,
                command_lexeme=cmd.lexeme,
                left=left.lexeme,
                right=right.lexeme,
                line=cmd.line,
            ),
            None,
        )

    @staticmethod
    def _parse_end(
        tokens: List[Token],
    ) -> Tuple[Optional[EndNode], Optional[ParserSyntaxError]]:
        """Parse 'انتهى' (must take zero arguments)."""
        cmd = tokens[0]
        if len(tokens) > 1:
            extra = tokens[1]
            return None, ParserSyntaxError(
                f"Syntax Error: Invalid program termination; '{cmd.lexeme}' takes no arguments "
                f"(unexpected '{extra.lexeme}')",
                line=extra.line,
                column=extra.column,
            )
        return EndNode(line=cmd.line), None

    @staticmethod
    def _parse_assignment(
        tokens: List[Token],
    ) -> Tuple[Optional[AssignNode], Optional[ParserSyntaxError]]:
        """Parse '<var> = <int>'."""
        first = tokens[0]
        if (
            len(tokens) == 3
            and tokens[0].type == TokenType.IDENTIFIER
            and tokens[1].type == TokenType.ASSIGN
            and tokens[2].type == TokenType.NUMBER
            and tokens[2].value is not None
        ):
            return (
                AssignNode(
                    variable=tokens[0].lexeme,
                    value=tokens[2].value,
                    line=first.line,
                ),
                None,
            )

        return None, ParserSyntaxError(
            "Syntax Error: Invalid Assignment Statement (expected '<variable> = <integer>')",
            line=first.line,
            column=first.column,
        )
