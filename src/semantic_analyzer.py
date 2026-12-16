"""Semantic Analyzer for the Arabic Command Compiler."""

from dataclasses import dataclass
from typing import List, Optional

from src.errors import SemanticError
from src.parser import (
    AssignStmt,
    BinaryOpStmt,
    DeclareStmt,
    EndStmt,
    PrintStmt,
    Program,
    Statement,
)
from src.symbol_table import SymbolTable


@dataclass
class SemanticResult:
    """Container for semantic analysis output."""

    symbol_table: SymbolTable
    errors: List[SemanticError]

    @property
    def has_errors(self) -> bool:
        return len(self.errors) > 0


class SemanticAnalyzer:
    """Validates variable declarations, initialization, and usage rules."""

    def analyze(
        self, program: Program, symbol_table: Optional[SymbolTable] = None
    ) -> SemanticResult:
        """Analyze an AST Program and return its symbol table and semantic errors."""
        table = symbol_table if symbol_table is not None else SymbolTable()
        errors: List[SemanticError] = []

        for stmt in program.statements:
            self._check_statement(stmt, table, errors)

        return SemanticResult(symbol_table=table, errors=errors)

    def _check_statement(
        self, stmt: Statement, table: SymbolTable, errors: List[SemanticError]
    ) -> None:
        if isinstance(stmt, DeclareStmt):
            if table.is_declared(stmt.variable):
                existing = table.lookup(stmt.variable)
                orig_line = existing.declared_line if existing else stmt.line
                errors.append(
                    SemanticError(
                        f"Semantic Error: Variable {stmt.variable} is already declared (originally at line {orig_line}).",
                        line=stmt.line,
                    )
                )
            else:
                table.declare(stmt.variable, stmt.line)
            return

        if isinstance(stmt, AssignStmt):
            if not table.is_declared(stmt.variable):
                errors.append(
                    SemanticError(
                        f"Semantic Error: Variable {stmt.variable} is not declared.",
                        line=stmt.line,
                    )
                )
            else:
                table.mark_initialized(stmt.variable)
            return

        if isinstance(stmt, BinaryOpStmt):
            operands = [stmt.left] if stmt.left == stmt.right else [stmt.left, stmt.right]
            for var_name in operands:
                self._check_variable_readable(var_name, stmt.line, table, errors)
            return

        if isinstance(stmt, PrintStmt):
            self._check_variable_readable(stmt.variable, stmt.line, table, errors)
            return

        if isinstance(stmt, EndStmt):
            return

    @staticmethod
    def _check_variable_readable(
        var_name: str,
        line: int,
        table: SymbolTable,
        errors: List[SemanticError],
    ) -> None:
        """Verify that a variable has been declared and initialized before being read."""
        if not table.is_declared(var_name):
            errors.append(
                SemanticError(
                    f"Semantic Error: Variable {var_name} is not declared.",
                    line=line,
                )
            )
        elif not table.is_initialized(var_name):
            errors.append(
                SemanticError(
                    f"Semantic Error: Variable {var_name} is used before initialization.",
                    line=line,
                )
            )
