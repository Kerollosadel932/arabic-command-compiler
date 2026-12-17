# Arabic Command Compiler

A clean, modular Python 3.12 compiler and interpreter for a simplified Arabic command language, built for **System Programming (CS321)** at the **Arab Academy for Science, Technology & Maritime Transport (AASTMT)**.

---

## 1. Project Idea and Objectives

The **Arabic Command Compiler** reads programs written with Arabic commands, validates lexical tokens, syntax grammar, and semantic rules, generates assembly-style intermediate code, and executes valid programs through a dedicated interpreter.

**Core Objectives:**
- Implement a clean, textbook five-phase compiler pipeline with strict separation of concerns.
- Keep all compiler phases strictly in logical UTF-8 Unicode without mixing terminal presentation into compiler logic.
- Detect and report clear, line-accurate Lexical, Syntax, and Semantic errors.
- Support both interactive console usage and reliable UTF-8 `.txt` source file execution.

---

## 2. Supported Arabic Commands

| Arabic Command | Example | Meaning | Execution Behavior |
|---|---|---|---|
| `عرف <var>` | `عرف س` | Declare variable | Registers `<var>` in the symbol table as uninitialized |
| `<var> = <int>` | `س = 10` | Assign value | Assigns integer `<int>` to `<var>` and marks it initialized |
| `<var> = <expr>` | `س = (ص + 3) * 2` | Assign expression | Evaluates an arithmetic expression and stores the result in `<var>` |
| `اجمع <v1> <v2>` | `اجمع س ص` | Add two variables | Computes `v1 + v2` and stores the result in `v1` |
| `اطرح <v1> <v2>` | `اطرح س ص` | Subtract two variables | Computes `v1 - v2` and stores the result in `v1` |
| `اطبع <var>` | `اطبع س` | Print variable | Prints the current integer value of `<var>` |
| `لو <cond>` | `لو س > 10` | Start a conditional | Runs the following lines only when the comparison is true |
| `وإلا` | `وإلا` | Alternative branch | Runs when the `لو` comparison was false |
| `نهاية` | `نهاية` | Close a conditional | Ends the `لو` block |
| `انتهى` | `انتهى` | End program | Halts execution immediately |

### Arithmetic expressions

Expressions may be used on the right-hand side of `=`. They accept integer
literals, declared variables, the operators `+ - * /`, unary minus, and
parentheses.

| Element | Example | Notes |
|---|---|---|
| `+` `-` | `س = ص + 3` | Lowest precedence, evaluated left to right |
| `*` `/` | `س = س * 2` | Higher precedence than `+` and `-` |
| `( )` | `س = (ص + 3) * 2` | Overrides the default precedence |
| unary `-` | `س = -5` | Negates a literal or a variable |
| `/` | `س = س / 3` | Integer division, truncated toward zero; division by zero is a runtime error |

### Conditional blocks

`لو` compares two expressions and runs a block when the comparison holds. The
block may carry an optional `وإلا` alternative and is always closed by `نهاية`.
Blocks can be nested.

```
لو س > 10
اطبع س
وإلا
اطبع ص
نهاية
```

| Operator | Meaning |
|---|---|
| `==` (or `=`) | equal |
| `!=` | not equal |
| `>` `<` | greater than, less than |
| `>=` `<=` | greater or equal, less or equal |

In the intermediate code a conditional becomes a compare-and-jump pair plus
labels, for example `JGT L1, S, 10` followed by `L1:`.

---

## 3. Compiler Architecture and Execution Pipeline

```mermaid
flowchart TD
    A["Source Code (Logical UTF-8 Arabic)"] --> B["1. Lexer (lexer.py)"]
    B -->|Lexical Errors| E["Error Reporter (errors.py)"]
    B -->|Token Stream| C["2. Parser (parser.py)"]
    C -->|Syntax Errors| E
    C -->|AST Program| D["3. Semantic Analyzer (semantic_analyzer.py)"]
    D <-->|Lookup / Update| ST["Symbol Table (symbol_table.py)"]
    D -->|Semantic Errors| E
    D -->|Validated AST| F["4. Intermediate Code Generator (intermediate_code.py)"]
    F -->|DECLARE, MOV, ADD, SUB, PRINT, END| G["5. Interpreter (interpreter.py)"]
    F --> H["Terminal Formatter (display.py)"]
    G --> H
```

- **Phase 1 — Lexer (`src/lexer.py`):** Scans source code without altering the raw source string, recognizes Arabic commands (both standard Unicode and Presentation Forms via per-token `NFKC`), identifiers, integers (ASCII & Arabic-Indic), and `=`.
- **Phase 2 — Parser & AST (`src/parser.py`, `src/ast_nodes.py`):** Validates line grammar and constructs typed AST nodes (`DeclareNode`, `AssignNode`, `BinaryOpNode`, `PrintNode`, `EndNode`).
- **Phase 3 — Symbol Table & Semantic Analyzer (`src/symbol_table.py`, `src/semantic_analyzer.py`):** Prevents duplicate declarations, undeclared variable usage, and uninitialized reads.
- **Phase 4 — Intermediate Code Generator (`src/intermediate_code.py`):** Emits `DECLARE`, `MOV`, `ADD`, `SUB`, `PRINT`, and `END` using a deterministic, collision-free `VariableMapper` (`س -> S`, `ص -> SAD`, etc.), stopping at `END`.
- **Phase 5 — Interpreter (`src/interpreter.py`):** Executes the AST sequentially with destination-first arithmetic (`س = س + ص`, `س = س - ص`) and stops at `انتهى`.

---

## 4. Project Structure

```text
arabic-command-compiler/
├── src/
│   ├── __init__.py
│   ├── ast_nodes.py
│   ├── compiler.py
│   ├── display.py
│   ├── errors.py
│   ├── intermediate_code.py
│   ├── interpreter.py
│   ├── lexer.py
│   ├── main.py
│   ├── parser.py
│   ├── semantic_analyzer.py
│   └── symbol_table.py
├── tests/
│   ├── __init__.py
│   ├── test_compiler.py
│   ├── test_display.py
│   ├── test_intermediate_code.py
│   ├── test_interpreter.py
│   ├── test_lexer.py
│   ├── test_parser.py
│   └── test_semantic.py
├── examples/
│   ├── valid_program.txt
│   └── invalid_program.txt
├── .gitignore
├── LICENSE
├── README.md
└── requirements.txt
```

---

## 5. Installation

1. Ensure **Python 3.12** is installed:
   ```powershell
   & "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe" --version
   ```
2. Clone or open the repository directory:
   ```powershell
   cd arabic-command-compiler
   ```
3. No mandatory third-party packages are required; the entire compiler and test suite run using only the Python 3.12 standard library.

---

## 6. How to Run the Compiler

Launch interactive console mode:
```powershell
& "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe" src/main.py
```

Optional flags:
- `--tokens`: Print lexical tokens when running a file.
- `--require-end`: Require every program to contain `انتهى`.
- `--legacy-bidi` / `--no-legacy-bidi`: Arabic shaping and BiDi formatting for the console. On by default when `arabic-reshaper` and `python-bidi` are installed; pass `--no-legacy-bidi` in a terminal that already renders Arabic.

---

### Web interface

```powershell
py src/web.py
```

Then open http://127.0.0.1:8000 (syntax highlighting, correct Arabic rendering).


## 7. How to Execute a Source File

Running a UTF-8 `.txt` file is the most reliable workflow across all Windows consoles:
```powershell
& "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe" src/main.py examples/valid_program.txt
```

---

## 8. Example Programs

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
انتهى
```

**Output:**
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
  07: END
  Variable Mapping: س -> S, ص -> SAD

--- Execution Output ---
  30

--- Arithmetic Trace ---
  ADD: س = 10 + 20 = 30

--- Symbol Table (Final State) ---
  س | declared_line=2 | initialized=True | value=30
  ص | declared_line=3 | initialized=True | value=20
```

---

## 9. Error Handling

The compiler stops before code generation or execution if any error is detected and reports exact line numbers:

| Error Category | Example Input | Error Message |
|---|---|---|
| Unknown command | `اقسم س ص` | `[Line 1, Col 1] Lexical Error: Unknown Command 'اقسم'` |
| Undeclared variable | `اطبع ع` | `[Line 1] Semantic Error: Variable ع is not declared.` |
| Invalid assignment | `س 10=` | `[Line 1, Col 1] Syntax Error: Invalid Assignment Statement (expected '<variable> = <integer>')` |
| Missing operand | `اجمع س` | `[Line 1, Col 1] Syntax Error: Missing operands; 'اجمع' requires two variables` |
| Wrong argument count | `عرف س ص` | `[Line 1, Col 7] Syntax Error: Incorrect number of arguments for 'عرف'; unexpected 'ص'` |
| Invalid syntax | `عرف 10` | `[Line 1, Col 5] Syntax Error: Expected variable name after 'عرف', got '10'` |
| Invalid termination | `انتهى س` | `[Line 1, Col 7] Syntax Error: Invalid program termination; 'انتهى' takes no arguments (unexpected 'س')` |

---

## 10. Dependencies

- **Runtime & Tests:** Python 3.12 Standard Library only (zero mandatory external dependencies).
- **Optional Display Extras:** `arabic-reshaper` and `python-bidi` are **not** required and are only used if you explicitly pass `--legacy-bidi`.

---

## 11. Testing Instructions

Run the complete `unittest` suite using Python 3.12:

```powershell
& "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe" -m unittest discover -s tests -v
```

---

## 12. Terminal Limitations and Recommended Configuration

- **Recommended Terminals (Full Native Arabic Support):**
  - **Windows Terminal** (`wt.exe`)
  Arabic support differs between terminals and versions. If letters appear disconnected or reversed (common in the VS Code integrated terminal and classic conhost), install the optional packages and pass `--legacy-bidi`:
    ```powershell
    python -m pip install arabic-reshaper python-bidi
    python src/main.py examples/valid_program.txt --legacy-bidi
    ```
- **Classic Windows PowerShell 5.1 (`conhost.exe`):**
  - Classic `conhost.exe` does not perform native Unicode BiDi reordering or Arabic glyph joining on console cells (`Consolas` font).
  - **Compiler behavior remains 100% accurate:** keyboard input and UTF-8 `.txt` files pass exact logical Arabic to the Lexer and produce correct execution output (`30`).
  - **Recommended practical fallback for PowerShell 5.1:** Write programs in a UTF-8 `.txt` editor (such as VS Code or Notepad) and run them via:
    ```powershell
    & "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe" src/main.py examples/valid_program.txt
    ```
    Or open PowerShell 5.1 inside **Windows Terminal**.
