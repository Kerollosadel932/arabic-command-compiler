"""Local web interface with syntax highlighting. Run: python src/web.py"""

import json
import re
import sys
import webbrowser
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.compiler import ArabicCommandCompiler
from src.interpreter import ExecutionResult, Interpreter
from src.lexer import _KEYWORD_ALIASES, KEYWORDS
from src.symbol_table import SymbolTable

PAGE = Path(__file__).with_name("web.html")
MAX_BYTES = 100_000


# (pattern in the compiler message, Arabic explanation using its first group)
HELP = [
    (r"Unknown Command '(.+)'", "الأمر «{}» غير معروف. الأوامر: عرف، اجمع، اطرح، اطبع، انتهى."),
    (r"Variable (\S+) is not declared", "المتغير «{0}» غير معرف. اكتب «عرف {0}» قبل استخدامه."),
    (r"Variable (\S+) is already declared", "المتغير «{}» معرف من قبل. احذف التعريف المكرر."),
    (r"Variable (\S+) is used before", "المتغير «{0}» ليس له قيمة. اكتب مثلا «{0} = 5» قبل استخدامه."),
    (r"Missing operand.*'(.+?)'", "الأمر «{}» ينقصه اسم متغير."),
    (r"Incorrect number of arguments for '(.+?)'", "الأمر «{}» مكتوب بعده كلام زيادة."),
    (r"Expected variable name", "المطلوب هنا اسم متغير، وليس رقما أو أمرا."),
    (r"Invalid Assignment", "الصيغة الصحيحة: اسم المتغير = رقم صحيح. مثال: س = 10"),
    (r"takes no arguments", "«انتهى» تكتب وحدها في السطر."),
    (r"too long", "الرقم طويل جدا. استخدم رقما أصغر."),
    (r"Invalid (integer literal|token)", "يوجد رقم أو كلمة مكتوبة خطأ. الأرقام صحيحة فقط."),
    (r"Unexpected character '(.+)'", "الرمز «{}» غير مسموح. احذفه."),
]


def explain(message: str) -> str:
    for pattern, text in HELP:
        match = re.search(pattern, message)
        if match:
            return text.format(*match.groups())
    return "راجع كتابة هذا السطر."

def expr_text(node):
    """Render an expression node back to readable text."""
    kind = type(node).__name__
    if kind == "NumberNode":
        return str(node.value)
    if kind == "VarNode":
        return node.name
    if kind == "BinExprNode":
        symbol = {"ADD": "+", "SUB": "-", "MUL": "*", "DIV": "/"}[node.operation]
        return f"({expr_text(node.left)} {symbol} {expr_text(node.right)})"
    return kind

def cond_text(condition):
    """Render a 'لو' comparison back to readable text."""
    symbol = {"EQ": "==", "NEQ": "!=", "GT": ">", "LT": "<", "GE": ">=", "LE": "<="}[condition.operation]
    return f"{expr_text(condition.left)} {symbol} {expr_text(condition.right)}"


def field_text(value):
    """Turn one AST field into something the page can print."""
    kind = type(value).__name__
    if kind in ("NumberNode", "VarNode", "BinExprNode"):
        return expr_text(value)
    if kind == "Condition":
        return cond_text(value)
    if isinstance(value, list):
        return f"{len(value)} statement(s)"
    return value

def trace(statements) -> list:
    """Run one statement at a time and record the variables after each."""
    interpreter, table = Interpreter(), SymbolTable()
    result, steps = ExecutionResult(symbol_table=table), []
    for node in statements:
        running = interpreter._execute_node(node, table, result)
        steps.append({
            "line": node.line,
            "vars": [f"{s.name} = {s.value if s.initialized else 'بدون قيمة'}" for s in table.all_symbols()],
            "output": list(result.outputs),
        })
        if not running:
            break
    return steps


def run_program(source: str) -> dict:
    """Compile and run the source, returning JSON-friendly results."""
    result = ArabicCommandCompiler().compile_and_run(source)
    data = {
        "ok": result.success,
        "phase": result.failed_phase,
        "errors": [{"line": e.line, "text": f"سطر {e.line}: {explain(e.message)}\n{e.format()}"} for e in result.errors],
        "steps": [],
        "tokens": [
            f"{t.line}: {t.type.name}  {t.lexeme}"
            for t in result.lexer_result.tokens
            if t.type.name not in ("NEWLINE", "EOF")
        ],
        "ast": [],
        "ir": [],
        "output": [],
        "symbols": [],
    }
    if result.parse_result:
        data["ast"] = [
            {
                "type": type(n).__name__,
                "fields": {k: field_text(v) for k, v in vars(n).items()},
            }
            for n in result.parse_result.program.statements
        ]
    if result.success:
        data["steps"] = trace(result.parse_result.program.statements)
        data["ir"] = result.ir_result.format_lines()
        data["output"] = result.execution_result.outputs
        data["symbols"] = [
            f"{s.name} = {s.value if s.initialized else 'بدون قيمة'}  (سطر {s.declared_line})"
            for s in result.execution_result.symbol_table.all_symbols()
        ]
    return data


class Handler(BaseHTTPRequestHandler):
    def _send(self, body: str, kind: str) -> None:
        raw = body.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", f"{kind}; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self) -> None:
        if self.path != "/":
            self.send_error(404)
            return
        words = {name: kind.name for name, kind in KEYWORDS.items()}
        words.update({alias: words[name] for alias, name in _KEYWORD_ALIASES.items()})
        page = PAGE.read_text(encoding="utf-8")
        self._send(page.replace("__KEYWORDS__", json.dumps(list(words))), "text/html")

    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length", 0))
        if self.path != "/run" or not 0 <= length <= MAX_BYTES:
            self.send_error(400)
            return
        try:
            data = run_program(self.rfile.read(length).decode("utf-8"))
        except (ValueError, UnicodeError) as exc:
            data = {"ok": False, "phase": "Runtime", "errors": [{"line": 0, "text": str(exc)}]}
        self._send(json.dumps(data), "application/json")


def main() -> None:
    server = ThreadingHTTPServer(("127.0.0.1", 8000), Handler)
    url = "http://127.0.0.1:8000"
    print(f"Open {url}  (Ctrl+C to stop)")
    webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
