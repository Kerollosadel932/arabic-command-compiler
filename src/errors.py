"""Custom error types and formatting for the Arabic Command Compiler."""

from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class CompilerError(Exception):
    """Base error for all compiler phases."""

    message: str
    line: int
    column: Optional[int] = None
    phase: str = "Compiler"

    def __post_init__(self) -> None:
        super().__init__(self.format())

    def format(self) -> str:
        """Return a human-readable error string including source location."""
        location = f"Line {self.line}"
        if self.column is not None:
            location += f", Col {self.column}"
        return f"[{location}] {self.message}"

    def __str__(self) -> str:
        return self.format()


@dataclass(frozen=True)
class LexicalError(CompilerError):
    """Raised or recorded during lexical analysis."""

    phase: str = "Lexical"


@dataclass(frozen=True)
class CompilerSyntaxError(CompilerError):
    """Raised or recorded during syntax analysis (parsing)."""

    phase: str = "Syntax"


@dataclass(frozen=True)
class SemanticError(CompilerError):
    """Raised or recorded during semantic analysis."""

    phase: str = "Semantic"


@dataclass(frozen=True)
class RuntimeExecutionError(CompilerError):
    """Raised during interpretation if an invalid runtime state occurs."""

    phase: str = "Runtime"
