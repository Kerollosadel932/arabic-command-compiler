"""Compiler error definitions for the Arabic Command Compiler."""

from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class CompilerError(Exception):
    """Base error raised or collected by compiler phases."""

    message: str
    line: int
    column: Optional[int] = None
    phase: str = "Compiler"

    def __post_init__(self) -> None:
        super().__init__(self.format())

    def format(self) -> str:
        """Format error message with 1-based line and optional column."""
        loc = f"Line {self.line}"
        if self.column is not None:
            loc += f", Col {self.column}"
        return f"[{loc}] {self.message}"

    def __str__(self) -> str:
        return self.format()


@dataclass(frozen=True)
class LexicalError(CompilerError):
    """Error detected during lexical analysis."""

    phase: str = "Lexical"


@dataclass(frozen=True)
class ParserSyntaxError(CompilerError):
    """Error detected during syntax analysis."""

    phase: str = "Syntax"


@dataclass(frozen=True)
class SemanticError(CompilerError):
    """Error detected during semantic analysis."""

    phase: str = "Semantic"


@dataclass(frozen=True)
class InterpreterError(CompilerError):
    """Error detected during runtime interpretation."""

    phase: str = "Runtime"
