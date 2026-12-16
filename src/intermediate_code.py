"""Intermediate Code Generator for the Arabic Command Compiler."""

from dataclasses import dataclass
from typing import Dict, List, Set, Tuple

from src.parser import (
    AssignStmt,
    BinaryOpStmt,
    DeclareStmt,
    EndStmt,
    PrintStmt,
    Program,
    Statement,
)

# Deterministic, collision-free transliteration table for Arabic letters.
# Unlike the assignment PDF's ad-hoc mapping (which mapped 'س' -> 'S' and 'ص' -> 'P'),
# every Arabic letter has an explicit, consistent phonetic symbol, and VariableMapper
# guarantees uniqueness across multi-character identifiers as well.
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
    """Represents a single intermediate representation (IR) instruction."""

    opcode: str
    operands: Tuple[str, ...]
    source_line: int

    def format(self) -> str:
        """Format instruction in assembly-like intermediate code syntax."""
        if not self.operands:
            return self.opcode
        return f"{self.opcode} {', '.join(self.operands)}"

    def __str__(self) -> str:
        return self.format()


class VariableMapper:
    """Maps Arabic variable names to consistent, collision-free IR identifiers."""

    def __init__(self) -> None:
        self._mapping: Dict[str, str] = {}
        self._used_names: Set[str] = set()

    def map_var(self, arabic_name: str) -> str:
        """Return the consistent IR symbol for the given Arabic variable name."""
        if arabic_name in self._mapping:
            return self._mapping[arabic_name]

        base = self._transliterate(arabic_name)
        candidate = base
        suffix = 2
        while candidate in self._used_names:
            candidate = f"{base}_{suffix}"
            suffix += 1

        self._mapping[arabic_name] = candidate
        self._used_names.add(candidate)
        return candidate

    def mapping(self) -> Dict[str, str]:
        """Return a copy of the Arabic-to-IR variable mapping table."""
        return dict(self._mapping)

    @staticmethod
    def _transliterate(name: str) -> str:
        """Convert an identifier into an uppercase ASCII base symbol."""
        normalized = name.translate(_DIGIT_TRANSLATION)
        parts: List[str] = []
        for ch in normalized:
            if ch in ARABIC_CHAR_MAP:
                parts.append(ARABIC_CHAR_MAP[ch])
            elif ch.isascii() and (ch.isalnum() or ch == "_"):
                parts.append(ch.upper())
            else:
                parts.append(f"U{ord(ch):X}")
        result = "".join(parts)
        return result or "VAR"


@dataclass
class IntermediateCodeResult:
    """Container for generated intermediate instructions and symbol mapping."""

    instructions: List[IRInstruction]
    variable_map: Dict[str, str]

    def format_lines(self) -> List[str]:
        """Return formatted IR instruction strings."""
        return [inst.format() for inst in self.instructions]

    def format_text(self) -> str:
        """Return newline-joined intermediate code text."""
        return "\n".join(self.format_lines())


class IntermediateCodeGenerator:
    """Translates a validated AST Program into readable intermediate code."""

    def generate(self, program: Program) -> IntermediateCodeResult:
        """Generate intermediate instructions for every statement in the AST."""
        mapper = VariableMapper()
        instructions: List[IRInstruction] = []

        for stmt in program.statements:
            instructions.append(self._translate_statement(stmt, mapper))
            if isinstance(stmt, EndStmt):
                break

        return IntermediateCodeResult(
            instructions=instructions,
            variable_map=mapper.mapping(),
        )

    @staticmethod
    def _translate_statement(stmt: Statement, mapper: VariableMapper) -> IRInstruction:
        if isinstance(stmt, DeclareStmt):
            ir_var = mapper.map_var(stmt.variable)
            return IRInstruction("DECLARE", (ir_var,), stmt.line)

        if isinstance(stmt, AssignStmt):
            ir_var = mapper.map_var(stmt.variable)
            return IRInstruction("MOV", (ir_var, str(stmt.value)), stmt.line)

        if isinstance(stmt, BinaryOpStmt):
            left_ir = mapper.map_var(stmt.left)
            right_ir = mapper.map_var(stmt.right)
            return IRInstruction(stmt.operation, (left_ir, right_ir), stmt.line)

        if isinstance(stmt, PrintStmt):
            ir_var = mapper.map_var(stmt.variable)
            return IRInstruction("PRINT", (ir_var,), stmt.line)

        if isinstance(stmt, EndStmt):
            return IRInstruction("END", (), stmt.line)

        raise TypeError(f"Unsupported AST statement type: {type(stmt).__name__}")
