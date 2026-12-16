# Arabic Command Compiler

A modular, five-phase compiler and interpreter written in Python 3 for a simplified Arabic command language. Developed as an academic project for **System Programming (CS321)** at the **Arab Academy for Science, Technology & Maritime Transport (AASTMT)**, Third Year (Computer Science Department).

---

## 1. Project Introduction

The **Arabic Command Compiler** reads programs written in Arabic commands, validates their lexical tokens, syntactic grammar, and semantic rules, translates valid programs into assembly-style intermediate code, and executes them with a built-in interpreter.

The application supports full UTF-8 Arabic text in both interactive multiline console mode and batch file-execution mode.

---

## 2. Project Objectives

- Implement all core compiler phases with clear separation of concerns:
  1. **Lexical Analysis**
  2. **Syntax Analysis (Parsing)**
  3. **Semantic Analysis & Symbol Table Management**
  4. **Intermediate Code Generation**
  5. **Interpretation / Execution**
- Detect and report **Lexical**, **Syntax**, and **Semantic** errors with exact line numbers and clear diagnostic messages.
- Provide a clean, dependency-free Python 3 codebase suitable for academic inspection and extension.

---

## 3. Supported Arabic Commands

| Arabic Command | Example | Meaning | Execution Behavior |
|---|---|---|---|
| `عرف <var>` | `عرف س` | Declare a variable | Registers `<var>` in the symbol table as uninitialized |
| `<var> = <int>` | `س = 10` | Assign an integer value | Stores integer literal `<int>` in `<var>` and marks it initialized |
| `اجمع <v1> <v2>` | `اجمع س ص` | Add two variables | Computes `v1 + v2`, stores result in `v1`, and displays the result |
| `اطرح <v1> <v2>` | `اطرح س ص` | Subtract two variables | Computes `v1 - v2`, stores result in `v1`, and displays the result |
| `اطبع <var>` | `اطبع س` | Print a variable | Prints `<var>`'s current integer value |
| `انتهى` | `انتهى` | End the program | Halts interpretation immediately |

### Language Grammar (EBNF)

```ebnf
program      ::= { statement NEWLINE } EOF
statement    ::= declare_stmt
               | assign_stmt
               | add_stmt
               | sub_stmt
               | print_stmt
               | end_stmt

declare_stmt ::= "عرف" IDENTIFIER
assign_stmt  ::= IDENTIFIER "=" NUMBER
add_stmt     ::= "اجمع" IDENTIFIER IDENTIFIER
sub_stmt     ::= "اطرح" IDENTIFIER IDENTIFIER
print_stmt   ::= "اطبع" IDENTIFIER
end_stmt     ::= "انتهى"
```

- Blank lines and `#` single-line comments are ignored while preserving accurate 1-based line numbers.
- Integer literals support standard ASCII digits (`0-9`), negative integers (`-5`), and Arabic-Indic digits (`٠-٩`).

---

## 4. Compiler Architecture

```mermaid
flowchart TD
    A["Source Code (Arabic Commands)"] --> B["Phase 1: Lexical Analyzer (lexer.py)"]
    B -->|Lexical Errors| E["Error Reporter (errors.py)"]
    B -->|Token Stream| C["Phase 2: Syntax Analyzer / Parser (parser.py)"]
    C -->|Syntax Errors| E
    C -->|AST Program| D["Phase 3: Semantic Analyzer (semantic_analyzer.py)"]
    D <-->|Lookup / Register| ST["Symbol Table (symbol_table.py)"]
    D -->|Semantic Errors| E
    D -->|Validated AST| F["Phase 4: Intermediate Code Generator (intermediate_code.py)"]
    F -->|IR Instructions| G["Phase 5: Interpreter / Execution Engine (interpreter.py)"]
    F -->|Display IR| H["Console Output (main.py)"]
    G -->|Runtime Results & Symbol Table| H
```

---

## 5. Explanation of Each Compiler Phase

### Phase 1: Lexical Analysis (`src/lexer.py`)
Scans the UTF-8 Arabic source line by line and converts characters into typed `Token` objects (`KEYWORD_DECLARE`, `KEYWORD_ADD`, `KEYWORD_SUB`, `KEYWORD_PRINT`, `KEYWORD_END`, `IDENTIFIER`, `NUMBER`, `ASSIGN`, `NEWLINE`, `EOF`).
- Rejects unexpected characters and malformed numeric literals (e.g., floats like `10.5` or `10س`).
- Detects unknown command words at the start of non-assignment lines (e.g., `اقسم س ص` -> `Lexical Error: Unknown Command 'اقسم'`).

### Phase 2: Syntax Analysis (`src/parser.py`)
Groups tokens by statement line and validates each command against the language grammar, constructing strongly typed AST nodes (`DeclareStmt`, `AssignStmt`, `BinaryOpStmt`, `PrintStmt`, `EndStmt`).
- Reports malformed assignments (e.g., `= 10`, `10 = س`, `س =`, `س 10 =`, `س = ص`) as `Syntax Error: Invalid Assignment Statement`.
- Reports missing or extra operands and invalid token types per command.

### Phase 3: Semantic Analysis & Symbol Table (`src/semantic_analyzer.py`, `src/symbol_table.py`)
Walks the AST while maintaining a `SymbolTable` (`SymbolEntry` records storing `name`, `declared_line`, `initialized`, and `value`).
- Rejects duplicate variable declarations.
- Rejects assignments, arithmetic operations, and `اطبع` calls referencing undeclared variables (e.g., `Semantic Error: Variable ع is not declared.`).
- Rejects reading uninitialized variables before a value has been assigned.

### Phase 4: Intermediate Code Generation (`src/intermediate_code.py`)
Translates the validated AST into readable, assembly-like `IRInstruction` objects (stopping once `انتهى` / `END` is reached so unreachable trailing commands are not emitted):

| Arabic Command | Intermediate Code |
|---|---|
| `عرف س` | `DECLARE S` |
| `عرف ص` | `DECLARE SAD` |
| `س = 10` | `MOV S, 10` |
| `ص = 20` | `MOV SAD, 20` |
| `اجمع س ص` | `ADD S, SAD` |
| `اطرح س ص` | `SUB S, SAD` |
| `اطبع س` | `PRINT S` |
| `انتهى` | `END` |

#### Consistent Internal Variable Mapping Convention
The assignment specification's example inconsistently mapped `س -> S` and `ص -> P`. To eliminate ambiguity and collisions across the full Arabic alphabet, `VariableMapper` uses a deterministic phonetic transliteration table (`ARABIC_CHAR_MAP`, where e.g. `س -> S`, `ص -> SAD`, `ع -> AIN`) plus automatic uniqueness suffixes (`_2`, `_3`, ...) if two distinct identifiers transliterate to the same base symbol. Every variable maps consistently across `DECLARE`, `MOV`, `ADD`, `SUB`, and `PRINT`.

### Phase 5: Interpretation / Execution Engine (`src/interpreter.py`)
Executes the validated program sequentially using a runtime `SymbolTable`:
- `اجمع س ص` and `اطرح س ص` follow destination-first accumulator semantics (`ADD S, SAD` updates `س = س + ص`; `SUB S, SAD` updates `س = س - ص`) and display the calculated result.
- `اطبع س` outputs the variable's current value.
- `انتهى` stops execution immediately; any instructions after `انتهى` are not executed.

---

## 6. Project Folder Structure

```text
arabic-command-compiler/
├── src/
│   ├── __init__.py
│   ├── main.py                # Console application (CLI + interactive menu)
│   ├── display.py             # Terminal-only Arabic reshaping & BiDi display formatter
│   ├── compiler.py            # End-to-end 5-phase pipeline coordinator
│   ├── lexer.py               # Phase 1: Lexical Analyzer
│   ├── parser.py              # Phase 2: Syntax Analyzer & AST nodes
│   ├── semantic_analyzer.py   # Phase 3: Semantic Analyzer
│   ├── symbol_table.py        # Symbol Table data structure
│   ├── intermediate_code.py   # Phase 4: Intermediate Code Generator & VariableMapper
│   ├── interpreter.py         # Phase 5: Interpreter / Execution Engine
│   └── errors.py              # Lexical, Syntax, Semantic, and Runtime error classes
├── tests/
│   ├── __init__.py
│   ├── test_lexer.py
│   ├── test_parser.py
│   ├── test_semantic.py
│   ├── test_intermediate_code.py
│   ├── test_interpreter.py
│   ├── test_display.py
│   └── test_compiler_pipeline.py
├── examples/
│   ├── valid_program.txt
│   └── invalid_program.txt
├── README.md
├── requirements.txt
├── .gitignore
└── LICENSE
```

---

## 7. Installation Instructions

1. Ensure **Python 3.10+** is installed:
   ```bash
   python --version
   ```
2. Clone the repository:
   ```bash
   git clone https://github.com/Kerollosadel932/arabic-command-compiler.git
   cd arabic-command-compiler
   ```
3. *(Recommended)* Create and activate a virtual environment, then install dependencies (`arabic-reshaper` and `python-bidi` for proper Arabic shaping and RTL display in Windows PowerShell 5.1):
   ```bash
   python -m venv .venv
   # Windows PowerShell:
   .venv\Scripts\Activate.ps1
   # Linux / macOS:
   source .venv/bin/activate

   pip install -r requirements.txt
   ```

---

## 8. How to Run the Application

### Interactive Console Mode
```bash
python src/main.py
```
From the menu you can:
1. Enter multiline Arabic commands interactively (finish input with `run` or `تشغيل`).
2. Load and run any `.txt` file.
3. Run the built-in sample program.
4. View the command reference.

### Run a Program File Directly
```bash
python src/main.py examples/valid_program.txt
```
Include `--tokens` to also inspect the lexical token stream:
```bash
python src/main.py examples/valid_program.txt --tokens
```

---

## 9. Example Programs and Expected Outputs

### Valid Program (`examples/valid_program.txt`)

**Input:**
```text
# برنامج تجريبي صحيح بلغة الأوامر العربية
عرف س
عرف ص
س = 10
ص = 20
اجمع س ص
اطبع س
اطبع ص
انتهى
```

**Expected Output:**
```text
--- Compilation Status ---
  All analysis phases passed successfully.

--- Intermediate Code ---
  01: DECLARE S
  02: DECLARE SAD
  03: MOV S, 10
  04: MOV SAD, 20
  05: ADD S, SAD
  06: PRINT S
  07: PRINT SAD
  08: END
  Variable Mapping: س -> S, ص -> SAD

--- Execution Results ---
  [ADD] س + ص = 30 (stored in س)
  س = 30
  ص = 20
  Program ended (انتهى).

--- Symbol Table (Final State) ---
  س | declared_line=2 | initialized=True | value=30
  ص | declared_line=3 | initialized=True | value=20
```

---

## 10. Error-Handling Examples

### 1. Lexical Error (Unknown Command)
**Input:**
```text
اقسم س ص
```
**Output:**
```text
--- Compilation Failed (Lexical Analysis) ---
  [Line 1, Col 1] Lexical Error: Unknown Command 'اقسم'
```

### 2. Syntax Error (Invalid Assignment Statement)
**Input:**
```text
س 10=
```
**Output:**
```text
--- Compilation Failed (Syntax Analysis) ---
  [Line 1, Col 1] Syntax Error: Invalid Assignment Statement (expected '<variable> = <integer>')
```

### 3. Semantic Error (Undeclared Variable)
**Input (`examples/invalid_program.txt`):**
```text
# برنامج يحتوي على أخطاء لاختبار المترجم
عرف س
س = 10
اطبع ع
انتهى
```
**Output:**
```text
--- Compilation Failed (Semantic Analysis) ---
  [Line 4] Semantic Error: Variable ع is not declared.
```

---

## 11. How to Run Automated Tests

Run the entire `unittest` suite from the repository root:

```bash
python -m unittest discover -s tests -v
```

---

## 12. Technologies Used

- **Python 3** (Standard Library: `dataclasses`, `enum`, `argparse`, `pathlib`, `typing`, `unittest`)
- **`arabic-reshaper` & `python-bidi`** for terminal-layer Arabic contextual shaping and RTL display in Windows PowerShell 5.1
- **UTF-8 Text Processing** for Arabic source files and console I/O
- **Git** for version control
