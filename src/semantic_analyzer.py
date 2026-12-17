"""Semantic Analyzer for the Arabic Command Compiler."""

from dataclasses import dataclass
from typing import List, Optional

from src.ast_nodes import (
    ASTNode,
    AssignNode,
    BinExprNode,
    BinaryOpNode,
    DeclareNode,
    EndNode,
    Expression,
    ExprAssignNode,
    IfNode,
    NumberNode,
    PrintNode,
    Program,
    VarNode,
)
from src.errors import SemanticError
from src.symbol_table import SymbolTable


@dataclass
class SemanticResult:
    """Result of semantic validation."""

    symbol_table: SymbolTable
    errors: List[SemanticError]

    @property
    def has_errors(self) -> bool:
        return len(self.errors) > 0


class SemanticAnalyzer:
    """Validates variable declarations, initialization, and termination rules."""

    def analyze(
        self,
        program: Program,
        symbol_table: Optional[SymbolTable] = None,
        *,
        require_end: bool = False,
    ) -> SemanticResult:
        """Validate all AST statements and return symbol table and semantic errors."""
        table = symbol_table if symbol_table is not None else SymbolTable()
        errors: List[SemanticError] = []
        has_end = False

        for stmt in program.statements:
            if isinstance(stmt, EndNode):
                has_end = True
            self._check_statement(stmt, table, errors)

        if require_end and not has_end:
            last_line = program.statements[-1].line if program.statements else 1
            errors.append(
                SemanticError(
                    "Semantic Error: Invalid program termination; missing 'انتهى' at end of program.",
                    line=last_line,
                )
            )

        return SemanticResult(symbol_table=table, errors=errors)

    def _check_statement(
        self, stmt: ASTNode, table: SymbolTable, errors: List[SemanticError]
    ) -> None:
        if isinstance(stmt, DeclareNode):
            if table.is_declared(stmt.variable):
                existing = table.lookup(stmt.variable)
                orig = existing.declared_line if existing else stmt.line
                errors.append(
                    SemanticError(
                        f"Semantic Error: Variable {stmt.variable} is already declared "
                        f"(originally at line {orig}).",
                        line=stmt.line,
                    )
                )
            else:
                table.declare(stmt.variable, stmt.line)
            return

        if isinstance(stmt, AssignNode):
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

        if isinstance(stmt, ExprAssignNode):
            if not table.is_declared(stmt.variable):
                errors.append(
                    SemanticError(
                        f"Semantic Error: Variable {stmt.variable} is not declared.",
                        line=stmt.line,
                    )
                )
            else:
                table.mark_initialized(stmt.variable)
            self._check_expression(stmt.expression, stmt.line, table, errors)
            return

        if isinstance(stmt, IfNode):
            self._check_expression(stmt.condition.left, stmt.line, table, errors)
            self._check_expression(stmt.condition.right, stmt.line, table, errors)
            for inner in stmt.then_body:
                self._check_statement(inner, table, errors)
            for inner in stmt.else_body:
                self._check_statement(inner, table, errors)
            return

        if isinstance(stmt, BinaryOpNode):
            operands = [stmt.left] if stmt.left == stmt.right else [stmt.left, stmt.right]
            for name in operands:
                self._check_readable(name, stmt.line, table, errors)
            return

        if isinstance(stmt, PrintNode):
            self._check_readable(stmt.variable, stmt.line, table, errors)
            return

        if isinstance(stmt, EndNode):
            return

    @classmethod
    def _check_expression(
        cls,
        expr: Expression,
        line: int,
        table: SymbolTable,
        errors: List[SemanticError],
    ) -> None:
        """Verify every variable read inside an expression is usable."""
        if isinstance(expr, NumberNode):
            return
        if isinstance(expr, VarNode):
            cls._check_readable(expr.name, line, table, errors)
            return
        if isinstance(expr, BinExprNode):
            cls._check_expression(expr.left, line, table, errors)
            cls._check_expression(expr.right, line, table, errors)
            return

    @staticmethod
    def _check_readable(
        var_name: str, line: int, table: SymbolTable, errors: List[SemanticError]
    ) -> None:
        """Verify variable is declared and initialized before being read."""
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
