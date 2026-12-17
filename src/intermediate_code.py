"""Intermediate Code Generator for the Arabic Command Compiler."""

from dataclasses import dataclass
from typing import Dict, List, Set, Tuple

from src.ast_nodes import (
    ASTNode,
    AssignNode,
    BinaryOpNode,
    DeclareNode,
    EndNode,
    PrintNode,
    Program,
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


class IntermediateCodeGenerator:
    """Translates a validated AST Program into IR instructions."""

    def generate(self, program: Program) -> IntermediateCodeResult:
        """Generate IR instructions, halting at EndNode so IR matches execution."""
        mapper = VariableMapper()
        instructions: List[IRInstruction] = []

        for stmt in program.statements:
            instructions.append(self._translate(stmt, mapper))
            if isinstance(stmt, EndNode):
                break

        return IntermediateCodeResult(
            instructions=instructions,
            variable_map=mapper.mapping(),
        )

    @staticmethod
    def _translate(stmt: ASTNode, mapper: VariableMapper) -> IRInstruction:
        if isinstance(stmt, DeclareNode):
            return IRInstruction("DECLARE", (mapper.map_var(stmt.variable),), stmt.line)
        if isinstance(stmt, AssignNode):
            return IRInstruction("MOV", (mapper.map_var(stmt.variable), str(stmt.value)), stmt.line)
        if isinstance(stmt, BinaryOpNode):
            return IRInstruction(
                stmt.operation,
                (mapper.map_var(stmt.left), mapper.map_var(stmt.right)),
                stmt.line,
            )
        if isinstance(stmt, PrintNode):
            return IRInstruction("PRINT", (mapper.map_var(stmt.variable),), stmt.line)
        if isinstance(stmt, EndNode):
            return IRInstruction("END", (), stmt.line)
        raise TypeError(f"Unsupported AST node: {type(stmt).__name__}")
