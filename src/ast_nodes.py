"""Abstract Syntax Tree (AST) node definitions for the Arabic Command Compiler."""

from dataclasses import dataclass
from typing import List, Union


@dataclass(frozen=True)
class DeclareNode:
    """Variable declaration node: عرف <var>."""

    variable: str
    line: int


@dataclass(frozen=True)
class AssignNode:
    """Integer assignment node: <var> = <int>."""

    variable: str
    value: int
    line: int


@dataclass(frozen=True)
class NumberNode:
    """Integer literal used inside an expression."""

    value: int
    line: int


@dataclass(frozen=True)
class VarNode:
    """Variable reference used inside an expression."""

    name: str
    line: int


@dataclass(frozen=True)
class BinExprNode:
    """Binary arithmetic expression: <left> <op> <right> (ADD, SUB, MUL, DIV)."""

    operation: str
    left: "Expression"
    right: "Expression"
    line: int


@dataclass(frozen=True)
class ExprAssignNode:
    """Expression assignment node: <var> = <expression>."""

    variable: str
    expression: "Expression"
    line: int


@dataclass(frozen=True)
class Condition:
    """Comparison used by a 'لو' block: <left> <op> <right>."""

    operation: str  # EQ, NEQ, GT, LT, GE, LE
    left: "Expression"
    right: "Expression"
    line: int


@dataclass(frozen=True)
class IfNode:
    """Conditional block: لو ... [وإلا ...] نهاية."""

    condition: Condition
    then_body: List["ASTNode"]
    else_body: List["ASTNode"]
    line: int


@dataclass(frozen=True)
class BinaryOpNode:
    """Two-variable arithmetic node: اجمع/اطرح <var1> <var2>."""

    operation: str  # "ADD" or "SUB"
    command_lexeme: str
    left: str
    right: str
    line: int


@dataclass(frozen=True)
class PrintNode:
    """Print variable node: اطبع <var>."""

    variable: str
    line: int


@dataclass(frozen=True)
class EndNode:
    """Program termination node: انتهى."""

    line: int


# Any node that can appear on the right-hand side of an assignment.
Expression = Union[NumberNode, VarNode, BinExprNode]

ASTNode = Union[
    DeclareNode,
    AssignNode,
    ExprAssignNode,
    BinExprNode,
    IfNode,
    PrintNode,
    EndNode,
]


@dataclass
class Program:
    """Root AST node containing parsed statements in source order."""

    statements: List[ASTNode]
