"""Symbol table implementation for tracking declared variables."""

from dataclasses import dataclass
from typing import Dict, List, Optional


@dataclass
class SymbolEntry:
    """Metadata and value for a declared variable."""

    name: str
    declared_line: int
    initialized: bool = False
    value: Optional[int] = None


class SymbolTable:
    """Maintains declared variables, initialization state, and runtime values."""

    def __init__(self) -> None:
        self._entries: Dict[str, SymbolEntry] = {}

    def declare(self, name: str, line: int) -> SymbolEntry:
        """Register a new variable declaration.

        Raises:
            ValueError: If the variable is already declared.
        """
        if name in self._entries:
            existing = self._entries[name]
            raise ValueError(
                f"Variable '{name}' is already declared at line {existing.declared_line}."
            )
        entry = SymbolEntry(name=name, declared_line=line)
        self._entries[name] = entry
        return entry

    def is_declared(self, name: str) -> bool:
        """Return True if the variable has been declared."""
        return name in self._entries

    def is_initialized(self, name: str) -> bool:
        """Return True if the variable has been declared and assigned a value."""
        entry = self._entries.get(name)
        return entry is not None and entry.initialized

    def lookup(self, name: str) -> Optional[SymbolEntry]:
        """Return SymbolEntry for the variable or None if undeclared."""
        return self._entries.get(name)

    def mark_initialized(self, name: str) -> None:
        """Mark a declared variable as initialized during semantic analysis.

        Raises:
            KeyError: If the variable is not declared.
        """
        entry = self._entries.get(name)
        if entry is None:
            raise KeyError(f"Variable '{name}' is not declared.")
        entry.initialized = True

    def assign(self, name: str, value: int) -> SymbolEntry:
        """Assign an integer value to a declared variable.

        Raises:
            KeyError: If the variable is not declared.
        """
        entry = self._entries.get(name)
        if entry is None:
            raise KeyError(f"Variable '{name}' is not declared.")
        entry.value = value
        entry.initialized = True
        return entry

    def get_value(self, name: str) -> int:
        """Retrieve the runtime integer value of an initialized variable.

        Raises:
            KeyError: If the variable is not declared.
            ValueError: If the variable is not initialized.
        """
        entry = self._entries.get(name)
        if entry is None:
            raise KeyError(f"Variable '{name}' is not declared.")
        if not entry.initialized or entry.value is None:
            raise ValueError(f"Variable '{name}' is not initialized.")
        return entry.value

    def all_symbols(self) -> List[SymbolEntry]:
        """Return all symbol entries in declaration order."""
        return list(self._entries.values())

    def clear(self) -> None:
        """Remove all entries from the symbol table."""
        self._entries.clear()
