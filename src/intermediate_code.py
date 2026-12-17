"""Intermediate Code Generator for the Arabic Command Compiler."""

from dataclasses import dataclass
from typing import Dict, List, Set, Tuple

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

ARABIC_CHAR_MAP: Dict[str, str] = {
    "ا": "A",
    "أ": "A",
    "إ": "A",
    "آ": "AA",
    "ب": "B",
    "ت": "T",
    "ث": "TH",
    "ج": "J",
    "ح": "H",
    "خ": "KH",
    "د": "D",
    "ذ": "DH",
    "ر": "R",
    "ز": "Z",
    "س": "S",
    "ش": "SH",
    "ص": "SAD",
    "ض": "DAD",
    "ط": "TA",
    "ظ": "ZA",
    "ع": "AIN",
    "غ": "GH",
    "ف": "F",
    "ق": "Q",
    "ك": "K",
    "ل": "L",
    "م": "M",
    "ن": "N",
    "ه": "HA",
    "ة": "TAH",
    "و": "W",
    "ؤ": "W",
    "ي": "Y",
    "ى": "YA",
    "ئ": "YA",
    "ء": "E",
}

_DIGIT_TRANSLATION = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")


@dataclass(frozen=True)
class IRInstruction:
    """Single intermediate representation instruction."""

    opcode: str
    operands: Tuple[str, ...]
    source_line: int

    def format(self) -> str:
        """Render instruction in readable assembly-like format."""
        if not self.operands:
            return self.opcode
        return f"{self.opcode} {', '.join(self.operands)}"

    def __str__(self) -> str:
        return self.format()


class VariableMapper:
    """Maps Arabic variable names deterministically to unique ASCII IR symbols."""

    def __init__(self) -> None:
        self._mapping: Dict[str, str] = {}
        self._used: Set[str] = set()

    def map_var(self, arabic_name: str) -> str:
        """Return consistent collision-free IR symbol for arabic_name."""
        if arabic_name in self._mapping:
            return self._mapping[arabic_name]

        base = self._transliterate(arabic_name)
        candidate = base
        suffix = 2
        while candidate in self._used:
            candidate = f"{base}_{suffix}"
            suffix += 1

        self._mapping[arabic_name] = candidate
        self._used.add(candidate)
        return candidate

    def mapping(self) -> Dict[str, str]:
        """Return copy of variable mapping table."""
        return dict(self._mapping)

    @staticmethod
    def _transliterate(name: str) -> str:
        normalized = name.translate(_DIGIT_TRANSLATION)
        parts: List[str] = []
        for ch in normalized:
            if ch in ARABIC_CHAR_MAP:
                parts.append(ARABIC_CHAR_MAP[ch])
            elif ch.isascii() and (ch.isalnum() or ch == "_"):
                parts.append(ch.upper())
            else:
                parts.append(f"U{ord(ch):X}")
        return "".join(parts) or "VAR"


@dataclass
class IntermediateCodeResult:
    """Generated intermediate instructions and Arabic-to-IR variable mapping."""

    instructions: List[IRInstruction]
    variable_map: Dict[str, str]

    def format_lines(self) -> List[str]:
        """Return formatted IR instruction strings."""
        return [inst.format() for inst in self.instructions]

    def format_text(self) -> str:
        """Return newline-joined IR text."""
        return "\n".join(self.format_lines())


_JUMP_OPS: Dict[str, str] = {
    "EQ": "JEQ",
    "NEQ": "JNE",
    "GT": "JGT",
    "LT": "JLT",
    "GE": "JGE",
    "LE": "JLE",
}


class LabelAllocator:
    """Hands out the L1, L2, ... labels used by conditional jumps."""

    def __init__(self) -> None:
        self._count = 0

    def next(self) -> str:
        """Return the next free label name."""
        self._count += 1
        return f"L{self._count}"


class TempAllocator:
    """Hands out the t1, t2, ... temporaries used for sub-expressions."""

    def __init__(self) -> None:
        self._count = 0

    def next(self) -> str:
        """Return the next free temporary name."""
        self._count += 1
        return f"t{self._count}"


class IntermediateCodeGenerator:
    """Translates a validated AST Program into IR instructions."""

    def generate(self, program: Program) -> IntermediateCodeResult:
        """Generate IR instructions, halting at EndNode so IR matches execution."""
        mapper = VariableMapper()
        temps = TempAllocator()
        labels = LabelAllocator()
        instructions: List[IRInstruction] = []

        self._emit_block(program.statements, mapper, temps, labels, instructions)

        return IntermediateCodeResult(
            instructions=instructions,
            variable_map=mapper.mapping(),
        )

    def _emit_block(
        self,
        statements: List[ASTNode],
        mapper: VariableMapper,
        temps: TempAllocator,
        labels: LabelAllocator,
        out: List[IRInstruction],
    ) -> bool:
        """Emit a statement list; return True once an 'انتهى' stops the program."""
        for stmt in statements:
            if isinstance(stmt, EndNode):
                out.append(IRInstruction("END", (), stmt.line))
                return True
            if isinstance(stmt, IfNode):
                if self._emit_if(stmt, mapper, temps, labels, out):
                    return True
                continue
            out.extend(self._translate(stmt, mapper, temps))
        return False

    def _emit_if(
        self,
        node: IfNode,
        mapper: VariableMapper,
        temps: TempAllocator,
        labels: LabelAllocator,
        out: List[IRInstruction],
    ) -> bool:
        """Emit a conditional block as compare, jump, labels and bodies."""
        left = _emit_expression(node.condition.left, mapper, temps, out)
        right = _emit_expression(node.condition.right, mapper, temps, out)
        jump = _JUMP_OPS[node.condition.operation]

        if not node.else_body:
            end_label = labels.next()
            out.append(IRInstruction(jump, (end_label, left, right), node.line))
            if self._emit_block(node.then_body, mapper, temps, labels, out):
                return True
            out.append(IRInstruction(f"{end_label}:", (), node.line))
            return False

        else_label = labels.next()
        end_label = labels.next()
        out.append(IRInstruction(jump, (else_label, left, right), node.line))
        if self._emit_block(node.then_body, mapper, temps, labels, out):
            return True
        out.append(IRInstruction("JMP", (end_label,), node.line))
        out.append(IRInstruction(f"{else_label}:", (), node.line))
        if self._emit_block(node.else_body, mapper, temps, labels, out):
            return True
        out.append(IRInstruction(f"{end_label}:", (), node.line))
        return False

    @staticmethod
    def _translate(
        stmt: ASTNode, mapper: VariableMapper, temps: TempAllocator
    ) -> List[IRInstruction]:
        if isinstance(stmt, DeclareNode):
            return [IRInstruction("DECLARE", (mapper.map_var(stmt.variable),), stmt.line)]
        if isinstance(stmt, AssignNode):
            return [
                IRInstruction(
                    "MOV", (mapper.map_var(stmt.variable), str(stmt.value)), stmt.line
                )
            ]
        if isinstance(stmt, ExprAssignNode):
            emitted: List[IRInstruction] = []
            operand = _emit_expression(stmt.expression, mapper, temps, emitted)
            emitted.append(
                IRInstruction("MOV", (mapper.map_var(stmt.variable), operand), stmt.line)
            )
            return emitted
        if isinstance(stmt, BinaryOpNode):
            return [
                IRInstruction(
                    stmt.operation,
                    (mapper.map_var(stmt.left), mapper.map_var(stmt.right)),
                    stmt.line,
                )
            ]
        if isinstance(stmt, PrintNode):
            return [IRInstruction("PRINT", (mapper.map_var(stmt.variable),), stmt.line)]
        if isinstance(stmt, EndNode):
            return [IRInstruction("END", (), stmt.line)]
        raise TypeError(f"Unsupported AST node: {type(stmt).__name__}")


def _emit_expression(
    expr: Expression,
    mapper: VariableMapper,
    temps: TempAllocator,
    emitted: List[IRInstruction],
) -> str:
    """Append the instructions for expr and return the operand holding its value.

    Nested operations are emitted innermost first into fresh temporaries, so
    'س = (ص + 3) * 2' becomes:
        ADD t1, SAD, 3
        MUL t2, t1, 2
        MOV S, t2
    """
    if isinstance(expr, NumberNode):
        return str(expr.value)
    if isinstance(expr, VarNode):
        return mapper.map_var(expr.name)
    if isinstance(expr, BinExprNode):
        left = _emit_expression(expr.left, mapper, temps, emitted)
        right = _emit_expression(expr.right, mapper, temps, emitted)
        temp = temps.next()
        emitted.append(IRInstruction(expr.operation, (temp, left, right), expr.line))
        return temp
    raise TypeError(f"Unsupported expression node: {type(expr).__name__}")
