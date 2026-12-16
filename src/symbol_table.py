"""Symbol table management for the Arabic Command Compiler."""

from dataclasses import dataclass
from typing import Dict, List, Optional


@dataclass
class SymbolEntry:
    """Represents a declared variable in the symbol table."""

    name: str
    declared_line: int
    initialized: bool = False
    value: Optional[int] = None


class SymbolTable:
    """Stores declared variables, initialization state, and runtime values."""

    def __init__(self) -> None:
        self._symbols: Dict[str, SymbolEntry] = {}

    def declare(self, name: str, line: int) -> SymbolEntry:
        """Register a new variable declaration.

        Raises:
            ValueError: If the variable is already declared.
        """
        if name in self._symbols:
            existing = self._symbols[name]
            raise ValueError(
                f"Variable '{name}' is already declared at line {existing.declared_line}."
            )
        entry = SymbolEntry(name=name, declared_line=line, initialized=False, value=None)
        self._symbols[name] = entry
        return entry

    def is_declared(self, name: str) -> bool:
        """Return True if the variable has been declared."""
        return name in self._symbols

    def is_initialized(self, name: str) -> bool:
        """Return True if the variable has been declared and assigned a value."""
        entry = self._symbols.get(name)
        return entry is not None and entry.initialized

    def lookup(self, name: str) -> Optional[SymbolEntry]:
        """Look up a variable entry by name, or return None if undeclared."""
        return self._symbols.get(name)

    def mark_initialized(self, name: str) -> None:
        """Mark a declared variable as initialized during static semantic checks.

        Raises:
            KeyError: If the variable has not been declared.
        """
        entry = self._symbols.get(name)
        if entry is None:
            raise KeyError(f"Variable '{name}' is not declared.")
        entry.initialized = True

    def assign(self, name: str, value: int) -> SymbolEntry:
        """Assign an integer value to a declared variable and mark it initialized.

        Raises:
            KeyError: If the variable has not been declared.
        """
        entry = self._symbols.get(name)
        if entry is None:
            raise KeyError(f"Variable '{name}' is not declared.")
        entry.value = value
        entry.initialized = True
        return entry

    def get_value(self, name: str) -> int:
        """Retrieve the runtime integer value of an initialized variable.

        Raises:
            KeyError: If the variable has not been declared.
            ValueError: If the variable has not been initialized.
        """
        entry = self._symbols.get(name)
        if entry is None:
            raise KeyError(f"Variable '{name}' is not declared.")
        if not entry.initialized or entry.value is None:
            raise ValueError(f"Variable '{name}' is not initialized.")
        return entry.value

    def all_symbols(self) -> List[SymbolEntry]:
        """Return all symbol entries in declaration order."""
        return list(self._symbols.values())

    def clear(self) -> None:
        """Reset the symbol table."""
        self._symbols.clear()
