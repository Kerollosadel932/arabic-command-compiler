"""Interpreter / Execution Engine for the Arabic Command Compiler."""

from dataclasses import dataclass, field
from typing import List, Optional, Tuple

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

        self._execute_block(program.statements, table, result)
        return result

    def _execute_block(
        self, statements: List[ASTNode], table: SymbolTable, result: ExecutionResult
    ) -> bool:
        """Run statements in order; return False if 'انتهى' halted the program."""
        for stmt in statements:
            if not self._execute_node(stmt, table, result):
                result.halted = True
                return False
        return True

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

        if isinstance(stmt, IfNode):
            if self._evaluate_condition(stmt.condition, table, stmt.line, result):
                return self._execute_block(stmt.then_body, table, result)
            return self._execute_block(stmt.else_body, table, result)

        if isinstance(stmt, ExprAssignNode):
            value = self._evaluate(stmt.expression, table, stmt.line, result)
            try:
                table.assign(stmt.variable, value)
            except KeyError as exc:
                raise InterpreterError(
                    f"Runtime Error: Variable {stmt.variable} is not declared.",
                    line=stmt.line,
                ) from exc
            result.arithmetic_trace.append(f"ASSIGN: {stmt.variable} = {value}")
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

    def _evaluate_condition(
        self, condition, table: SymbolTable, line: int, result: ExecutionResult
    ) -> bool:
        """Evaluate a comparison between two expressions."""
        left = self._evaluate(condition.left, table, line, result)
        right = self._evaluate(condition.right, table, line, result)

        if condition.operation == "EQ":
            return left == right
        if condition.operation == "NEQ":
            return left != right
        if condition.operation == "GT":
            return left > right
        if condition.operation == "LT":
            return left < right
        if condition.operation == "GE":
            return left >= right
        if condition.operation == "LE":
            return left <= right

        raise InterpreterError(
            f"Runtime Error: Unsupported comparison '{condition.operation}'.",
            line=line,
        )

    def _evaluate(
        self,
        expr: Expression,
        table: SymbolTable,
        line: int,
        result: ExecutionResult,
    ) -> int:
        """Evaluate an expression tree to an integer value."""
        if isinstance(expr, NumberNode):
            return expr.value

        if isinstance(expr, VarNode):
            return self._read_var(table, expr.name, line)

        if isinstance(expr, BinExprNode):
            left_val = self._evaluate(expr.left, table, line, result)
            right_val = self._evaluate(expr.right, table, line, result)

            if expr.operation == "ADD":
                computed = left_val + right_val
                op_sym = "+"
            elif expr.operation == "SUB":
                computed = left_val - right_val
                op_sym = "-"
            elif expr.operation == "MUL":
                computed = left_val * right_val
                op_sym = "*"
            elif expr.operation == "DIV":
                if right_val == 0:
                    raise InterpreterError(
                        "Runtime Error: Division by zero.", line=line
                    )
                computed = self._truncate_division(left_val, right_val)
                op_sym = "/"
            else:
                raise InterpreterError(
                    f"Runtime Error: Unsupported operation '{expr.operation}'.",
                    line=line,
                )

            result.arithmetic_trace.append(
                f"EXPR {expr.operation}: {left_val} {op_sym} {right_val} = {computed}"
            )
            return computed

        raise InterpreterError(
            f"Runtime Error: Unsupported expression '{type(expr).__name__}'.",
            line=line,
        )

    @staticmethod
    def _truncate_division(left: int, right: int) -> int:
        """Integer division that truncates toward zero, like C and Java."""
        quotient = abs(left) // abs(right)
        return quotient if (left >= 0) == (right >= 0) else -quotient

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
