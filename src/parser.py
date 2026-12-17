"""Syntax Analyzer (Parser) for the Arabic Command Compiler."""

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from src.ast_nodes import (
    ASTNode,
    AssignNode,
    BinExprNode,
    BinaryOpNode,
    DeclareNode,
    EndNode,
    Expression,
    ExprAssignNode,
    NumberNode,
    PrintNode,
    Program,
    VarNode,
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


_ADDITIVE_OPS: Dict[TokenType, str] = {
    TokenType.PLUS: "ADD",
    TokenType.MINUS: "SUB",
}

_MULTIPLICATIVE_OPS: Dict[TokenType, str] = {
    TokenType.STAR: "MUL",
    TokenType.SLASH: "DIV",
}


class _TokenCursor:
    """Reads a token list left to right while parsing one expression."""

    def __init__(self, tokens: List[Token]) -> None:
        self._tokens = tokens
        self._position = 0

    def peek(self) -> Optional[Token]:
        """Return the next token without consuming it, or None at the end."""
        if self._position < len(self._tokens):
            return self._tokens[self._position]
        return None

    def advance(self) -> Optional[Token]:
        """Consume and return the next token, or None at the end."""
        token = self.peek()
        if token is not None:
            self._position += 1
        return token


# --- Expression grammar (recursive descent, precedence by nesting) ---------
#
#   expression      := additive
#   additive        := multiplicative (('+' | '-') multiplicative)*
#   multiplicative  := factor (('*' | '/') factor)*
#   factor          := NUMBER | IDENTIFIER | '(' expression ')' | '-' factor
#
# '+' and '-' are the lowest precedence, '*' and '/' bind tighter, and
# parentheses override both. Every call returns (node, error).


def _parse_expression(
    cursor: _TokenCursor, fallback_line: int
) -> Tuple[Optional[Expression], Optional[ParserSyntaxError]]:
    """Parse a full expression (lowest precedence level)."""
    return _parse_additive(cursor, fallback_line)


def _parse_additive(
    cursor: _TokenCursor, fallback_line: int
) -> Tuple[Optional[Expression], Optional[ParserSyntaxError]]:
    """Parse a chain of '+' and '-' operations."""
    node, error = _parse_multiplicative(cursor, fallback_line)
    if error is not None:
        return None, error

    while True:
        operator = cursor.peek()
        if operator is None or operator.type not in _ADDITIVE_OPS:
            break
        cursor.advance()
        right, error = _parse_multiplicative(cursor, operator.line)
        if error is not None:
            return None, error
        node = BinExprNode(
            operation=_ADDITIVE_OPS[operator.type],
            left=node,
            right=right,
            line=operator.line,
        )

    return node, None


def _parse_multiplicative(
    cursor: _TokenCursor, fallback_line: int
) -> Tuple[Optional[Expression], Optional[ParserSyntaxError]]:
    """Parse a chain of '*' and '/' operations."""
    node, error = _parse_factor(cursor, fallback_line)
    if error is not None:
        return None, error

    while True:
        operator = cursor.peek()
        if operator is None or operator.type not in _MULTIPLICATIVE_OPS:
            break
        cursor.advance()
        right, error = _parse_factor(cursor, operator.line)
        if error is not None:
            return None, error
        node = BinExprNode(
            operation=_MULTIPLICATIVE_OPS[operator.type],
            left=node,
            right=right,
            line=operator.line,
        )

    return node, None


def _parse_factor(
    cursor: _TokenCursor, fallback_line: int
) -> Tuple[Optional[Expression], Optional[ParserSyntaxError]]:
    """Parse a number, a variable, a parenthesised expression or a negation."""
    token = cursor.peek()
    if token is None:
        return None, ParserSyntaxError(
            "Syntax Error: Missing operand in expression",
            line=fallback_line,
        )

    if token.type == TokenType.NUMBER:
        cursor.advance()
        return NumberNode(value=token.value, line=token.line), None

    if token.type == TokenType.IDENTIFIER:
        cursor.advance()
        return VarNode(name=token.lexeme, line=token.line), None

    if token.type == TokenType.LPAREN:
        cursor.advance()
        inner, error = _parse_expression(cursor, token.line)
        if error is not None:
            return None, error
        closing = cursor.peek()
        if closing is None or closing.type != TokenType.RPAREN:
            return None, ParserSyntaxError(
                "Syntax Error: Missing closing ')' in expression",
                line=token.line,
                column=token.column,
            )
        cursor.advance()
        return inner, None

    if token.type == TokenType.MINUS:
        cursor.advance()
        operand, error = _parse_factor(cursor, token.line)
        if error is not None:
            return None, error
        if isinstance(operand, NumberNode):
            return NumberNode(value=-operand.value, line=operand.line), None
        return (
            BinExprNode(
                operation="SUB",
                left=NumberNode(value=0, line=token.line),
                right=operand,
                line=token.line,
            ),
            None,
        )

    return None, ParserSyntaxError(
        f"Syntax Error: Expected a number, a variable or '(' but got '{token.lexeme}'",
        line=token.line,
        column=token.column,
    )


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
    ) -> Tuple[Optional[ASTNode], Optional[ParserSyntaxError]]:
        """Parse '<var> = <expression>'.

        A single integer literal keeps the original AssignNode; anything else
        becomes an ExprAssignNode holding the expression tree.
        """
        first = tokens[0]
        if (
            len(tokens) >= 3
            and tokens[0].type == TokenType.IDENTIFIER
            and tokens[1].type == TokenType.ASSIGN
        ):
            cursor = _TokenCursor(tokens[2:])
            expression, error = _parse_expression(cursor, tokens[1].line)
            if error is not None:
                return None, error

            leftover = cursor.peek()
            if leftover is not None:
                return None, ParserSyntaxError(
                    f"Syntax Error: Unexpected '{leftover.lexeme}' after expression",
                    line=leftover.line,
                    column=leftover.column,
                )

            if isinstance(expression, NumberNode):
                return (
                    AssignNode(
                        variable=first.lexeme,
                        value=expression.value,
                        line=first.line,
                    ),
                    None,
                )

            return (
                ExprAssignNode(
                    variable=first.lexeme,
                    expression=expression,
                    line=first.line,
                ),
                None,
            )

        return None, ParserSyntaxError(
            "Syntax Error: Invalid Assignment Statement "
            "(expected '<variable> = <expression>')",
            line=first.line,
            column=first.column,
        )
