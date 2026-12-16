"""End-to-end compilation and execution pipeline for the Arabic Command Compiler."""

from dataclasses import dataclass, field
from typing import List, Optional

from src.errors import CompilerError
from src.intermediate_code import IntermediateCodeGenerator, IntermediateCodeResult
from src.interpreter import ExecutionResult, Interpreter
from src.lexer import Lexer, LexerResult
from src.parser import ParseResult, Parser
from src.semantic_analyzer import SemanticAnalyzer, SemanticResult


@dataclass
class CompilationResult:
    """Aggregates outputs and errors across all compiler phases."""

    source: str
    lexer_result: Optional[LexerResult] = None
    parse_result: Optional[ParseResult] = None
    semantic_result: Optional[SemanticResult] = None
    ir_result: Optional[IntermediateCodeResult] = None
    execution_result: Optional[ExecutionResult] = None
    errors: List[CompilerError] = field(default_factory=list)
    failed_phase: Optional[str] = None

    @property
    def success(self) -> bool:
        return len(self.errors) == 0


class ArabicCommandCompiler:
    """Coordinates Lexical, Syntax, Semantic, IR Generation, and Execution phases."""

    def __init__(self) -> None:
        self.lexer = Lexer()
        self.parser = Parser()
        self.semantic_analyzer = SemanticAnalyzer()
        self.ir_generator = IntermediateCodeGenerator()
        self.interpreter = Interpreter()

    def compile_and_run(self, source: str) -> CompilationResult:
        """Run the full 5-phase compiler pipeline on Arabic source code."""
        result = CompilationResult(source=source)

        # Phase 1: Lexical Analysis
        lex_res = self.lexer.tokenize(source)
        result.lexer_result = lex_res
        if lex_res.has_errors:
            result.errors = list(lex_res.errors)
            result.failed_phase = "Lexical Analysis"
            return result

        # Phase 2: Syntax Analysis
        parse_res = self.parser.parse(lex_res.tokens)
        result.parse_result = parse_res
        if parse_res.has_errors:
            result.errors = list(parse_res.errors)
            result.failed_phase = "Syntax Analysis"
            return result

        # Phase 3: Semantic Analysis
        sem_res = self.semantic_analyzer.analyze(parse_res.program)
        result.semantic_result = sem_res
        if sem_res.has_errors:
            result.errors = list(sem_res.errors)
            result.failed_phase = "Semantic Analysis"
            return result

        # Phase 4: Intermediate Code Generation
        ir_res = self.ir_generator.generate(parse_res.program)
        result.ir_result = ir_res

        # Phase 5: Interpretation / Execution
        exec_res = self.interpreter.execute(parse_res.program)
        result.execution_result = exec_res

        return result
