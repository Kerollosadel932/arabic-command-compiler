"""Interpreter / Execution Engine for the Arabic Command Compiler."""

from dataclasses import dataclass, field
from typing import List, Optional, Tuple

from src.errors import RuntimeExecutionError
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
class ExecutionResult:
    """Captures runtime state, printed output, and arithmetic trace."""

    symbol_table: SymbolTable
    outputs: List[str] = field(default_factory=list)
    printed_values: List[Tuple[str, int]] = field(default_factory=list)
    arithmetic_results: List[Tuple[str, str, int]] = field(default_factory=list)
    halted: bool = False


class Interpreter:
    """Executes validated Arabic command AST statements sequentially."""

    def execute(
        self, program: Program, symbol_table: Optional[SymbolTable] = None
    ) -> ExecutionResult:
        """Execute statements until completion or until 'انتهى' is encountered."""
        table = symbol_table if symbol_table is not None else SymbolTable()
        result = ExecutionResult(symbol_table=table)

        for stmt in program.statements:
            should_continue = self._execute_statement(stmt, table, result)
            if not should_continue:
                result.halted = True
                break

        return result

    def _execute_statement(
        self, stmt: Statement, table: SymbolTable, result: ExecutionResult
    ) -> bool:
        """Execute a single statement; return False when program terminates."""
        if isinstance(stmt, DeclareStmt):
            try:
                table.declare(stmt.variable, stmt.line)
            except ValueError as exc:
                raise RuntimeExecutionError(str(exc), line=stmt.line) from exc
            return True

        if isinstance(stmt, AssignStmt):
            try:
                table.assign(stmt.variable, stmt.value)
            except KeyError as exc:
                raise RuntimeExecutionError(
                    f"Runtime Error: Variable {stmt.variable} is not declared.",
                    line=stmt.line,
                ) from exc
            return True

        if isinstance(stmt, BinaryOpStmt):
            left_val = self._read_var(table, stmt.left, stmt.line)
            right_val = self._read_var(table, stmt.right, stmt.line)

            if stmt.operation == "ADD":
                computed = left_val + right_val
                op_symbol = "+"
            elif stmt.operation == "SUB":
                computed = left_val - right_val
                op_symbol = "-"
            else:
                raise RuntimeExecutionError(
                    f"Runtime Error: Unsupported operation '{stmt.operation}'.",
                    line=stmt.line,
                )

            table.assign(stmt.left, computed)
            result.arithmetic_results.append((stmt.operation, stmt.left, computed))
            result.outputs.append(
                f"[{stmt.operation}] {stmt.left} {op_symbol} {stmt.right} = {computed} (stored in {stmt.left})"
            )
            return True

        if isinstance(stmt, PrintStmt):
            val = self._read_var(table, stmt.variable, stmt.line)
            result.printed_values.append((stmt.variable, val))
            result.outputs.append(f"{stmt.variable} = {val}")
            return True

        if isinstance(stmt, EndStmt):
            result.outputs.append("Program ended (انتهى).")
            return False

        raise RuntimeExecutionError(
            f"Runtime Error: Unknown AST node '{type(stmt).__name__}'.",
            line=getattr(stmt, "line", 0),
        )

    @staticmethod
    def _read_var(table: SymbolTable, name: str, line: int) -> int:
        """Read an initialized variable's runtime integer value safely."""
        try:
            return table.get_value(name)
        except KeyError as exc:
            raise RuntimeExecutionError(
                f"Runtime Error: Variable {name} is not declared.",
                line=line,
            ) from exc
        except ValueError as exc:
            raise RuntimeExecutionError(
                f"Runtime Error: Variable {name} is used before initialization.",
                line=line,
            ) from exc
