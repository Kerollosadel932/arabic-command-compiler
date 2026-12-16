"""Interpreter / Execution Engine for the Arabic Command Compiler."""

from dataclasses import dataclass, field
from typing import List, Optional, Tuple

from src.ast_nodes import (
    ASTNode,
    AssignNode,
    BinaryOpNode,
    DeclareNode,
    EndNode,
    PrintNode,
    Program,
)
from src.errors import InterpreterError
from src.symbol_table import SymbolTable


@dataclass
class ExecutionResult:
    """Captures runtime symbol table, printed output, and arithmetic trace."""

    symbol_table: SymbolTable
    outputs: List[str] = field(default_factory=list)
    printed_values: List[Tuple[str, int]] = field(default_factory=list)
    arithmetic_trace: List[str] = field(default_factory=list)
    halted: bool = False


class Interpreter:
    """Executes validated AST statements sequentially."""

    def execute(
        self, program: Program, symbol_table: Optional[SymbolTable] = None
    ) -> ExecutionResult:
        """Execute statements until program end or 'انتهى'."""
        table = symbol_table if symbol_table is not None else SymbolTable()
        result = ExecutionResult(symbol_table=table)

        for stmt in program.statements:
            should_continue = self._execute_node(stmt, table, result)
            if not should_continue:
                result.halted = True
                break

        return result

    def _execute_node(
        self, stmt: ASTNode, table: SymbolTable, result: ExecutionResult
    ) -> bool:
        if isinstance(stmt, DeclareNode):
            try:
                table.declare(stmt.variable, stmt.line)
            except ValueError as exc:
                raise InterpreterError(str(exc), line=stmt.line) from exc
            return True

        if isinstance(stmt, AssignNode):
            try:
                table.assign(stmt.variable, stmt.value)
            except KeyError as exc:
                raise InterpreterError(
                    f"Runtime Error: Variable {stmt.variable} is not declared.",
                    line=stmt.line,
                ) from exc
            return True

        if isinstance(stmt, BinaryOpNode):
            left_val = self._read_var(table, stmt.left, stmt.line)
            right_val = self._read_var(table, stmt.right, stmt.line)
            if stmt.operation == "ADD":
                computed = left_val + right_val
                op_sym = "+"
            elif stmt.operation == "SUB":
                computed = left_val - right_val
                op_sym = "-"
            else:
                raise InterpreterError(
                    f"Runtime Error: Unsupported operation '{stmt.operation}'.",
                    line=stmt.line,
                )

            table.assign(stmt.left, computed)
            result.arithmetic_trace.append(
                f"{stmt.operation}: {stmt.left} = {left_val} {op_sym} {right_val} = {computed}"
            )
            return True

        if isinstance(stmt, PrintNode):
            val = self._read_var(table, stmt.variable, stmt.line)
            result.printed_values.append((stmt.variable, val))
            result.outputs.append(str(val))
            return True

        if isinstance(stmt, EndNode):
            return False

        raise InterpreterError(
            f"Runtime Error: Unsupported AST node '{type(stmt).__name__}'.",
            line=getattr(stmt, "line", 0),
        )

    @staticmethod
    def _read_var(table: SymbolTable, name: str, line: int) -> int:
        try:
            return table.get_value(name)
        except KeyError as exc:
            raise InterpreterError(
                f"Runtime Error: Variable {name} is not declared.",
                line=line,
            ) from exc
        except ValueError as exc:
            raise InterpreterError(
                f"Runtime Error: Variable {name} is used before initialization.",
                line=line,
            ) from exc
