#!/usr/bin/env python3
"""
CMIR v0.1 -> Java deterministic emitter (Bootstrap Step B3). No AI. Same
CMIR always produces the same Java (instructions section 23/24).

DISPLAY formatting rules were derived from REAL GnuCOBOL oracle output
(not assumed): PIC S9(n) DISPLAY emits a leading '+'/'-' sign followed by
n zero-padded digits of the absolute value (verified against
dataset_b2/train/c009/oracle_stdout.bin = "-0015\n" for a PIC S9(4) value
of -15); PIC 9(n) (UNSIGNED) emits n zero-padded digits with no sign;
PIC X(n) (STRING) emits the value left-justified, space-padded to n
characters. All 100 CMIR references in dataset_b3_ir/ are verified against
their real COBOL oracle output using exactly this emitter before any
model training (instructions section 22/26).

Business logic is never added or "helpfully" completed here - a CMIR
statement this emitter does not recognize, or an OPEN node, causes
JAVA_EMIT to fail explicitly rather than guess (instructions section 25).
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from cmir_parser import parse, CMIRParseError  # noqa: E402


class CMIREmitError(Exception):
    pass


def pascal_case(name):
    """Sanitizes an arbitrary CMIR PROGRAM name into a valid Java
    identifier / filename. The CMIR grammar only permits clean
    alphanumeric-hyphen program names (see 13_cmir spec), so this
    sanitization never changes behavior for any valid reference or
    well-formed model CMIR; it exists purely so that GARBLED model output
    which nonetheless still tokenizes as a 'PROGRAM <name>' line (e.g.
    containing '/', '>' or other characters illegal in a filename/Java
    identifier) fails at compile/behavior evaluation rather than crashing
    the harness with an OS-level file-write error - an infrastructure
    robustness fix, not a repair of the model's semantic content."""
    safe = re.sub(r"[^A-Za-z0-9_-]", "", name)
    parts = [p for p in safe.replace("-", "_").split("_") if p]
    result = "".join(p[0].upper() + p[1:].lower() for p in parts) if parts else "Program"
    if not result or result[0].isdigit():
        result = "P" + result
    return result


def java_var_name(cobol_name):
    parts = cobol_name.replace("-", "_").split("_")
    parts = [p for p in parts if p]
    if not parts:
        return "v"
    return parts[0].lower() + "".join(p[0].upper() + p[1:].lower() for p in parts[1:])


class Emitter:
    def __init__(self, ast):
        self.tag, self.name, self.decls, self.stmts = ast
        self.var_types = {}   # name -> ("DECIMAL", total, frac, sign) | ("STRING", length)
        self.array_types = {}
        self.const88 = {}     # name -> (parent, condop, operand)
        self.lines = []
        self.indent = 2

    def emit(self, s=""):
        self.lines.append(" " * self.indent + s if s else "")

    def jname(self, name):
        return java_var_name(name)

    def jop(self, op):
        kind = op[0]
        if kind == "VAR":
            return self.jname(op[1])
        if kind == "INT":
            return str(op[1])
        if kind == "DECIMAL":
            if "." in op[1]:
                raise CMIREmitError("fractional DECIMAL literals not supported in v0.1 emitter (frac=0 only)")
            return op[1]
        if kind == "STRING":
            escaped = op[1].replace("\\", "\\\\").replace('"', '\\"')
            return f'"{escaped}"'
        if kind == "ARR":
            name, idx = op[1], op[2]
            return f"{self.jname(name)}[(int)({self.jop(idx)}) - 1]"
        raise CMIREmitError(f"unknown operand {op!r}")

    def jexpr(self, expr):
        if expr[0] == "EXPR_OP":
            op_map = {"ADD": "+", "SUB": "-", "MUL": "*", "DIV": "/"}
            return f"({self.jexpr(expr[2])} {op_map[expr[1]]} {self.jexpr(expr[3])})"
        return self.jop(expr)

    def jcond(self, cond):
        if cond[0] == "TRUE_88":
            return self.jconst88_expr(cond[1])
        if cond[0] == "NOT_88":
            return f"!({self.jconst88_expr(cond[1])})"
        if cond[0] == "COND":
            op_map = {"EQ": "==", "NE": "!=", "GT": ">", "GE": ">=", "LT": "<", "LE": "<="}
            a, b = cond[2], cond[3]
            if a[0] == "STRING" or b[0] == "STRING":
                lhs = self.jop(a)
                rhs = self.jop(b)
                if cond[1] == "EQ":
                    return f"{lhs}.equals({rhs})"
                if cond[1] == "NE":
                    return f"!{lhs}.equals({rhs})"
                raise CMIREmitError("only EQ/NE supported for STRING comparisons")
            return f"{self.jop(a)} {op_map[cond[1]]} {self.jop(b)}"
        raise CMIREmitError(f"unknown cond {cond!r}")

    def jconst88_expr(self, const_name):
        parent, condop, operand = self.const88[const_name]
        op_map = {"EQ": "==", "NE": "!="}
        parent_type = self.var_types[parent]
        if parent_type[0] == "STRING":
            rhs = self.jop(operand)
            return f"{self.jname(parent)}.equals({rhs})" if condop == "EQ" else f"!{self.jname(parent)}.equals({rhs})"
        return f"{self.jname(parent)} {op_map[condop]} {self.jop(operand)}"

    def process_decls(self):
        for d in self.decls:
            tag = d[0]
            if tag == "VAR_DECIMAL":
                _, name, total, frac, sign, init = d
                self.var_types[name] = ("DECIMAL", total, frac, sign)
                init_val = 0
                if init:
                    if init[0] == "INIT_INT":
                        init_val = init[1]
                    else:
                        raise CMIREmitError("INIT_DECIMAL not supported in v0.1 emitter (frac=0 only)")
                self.emit(f"long {self.jname(name)} = {init_val}L;")
            elif tag == "VAR_STRING":
                _, name, length, init = d
                self.var_types[name] = ("STRING", length)
                init_str = init[1] if init else ""
                escaped = init_str.replace("\\", "\\\\").replace('"', '\\"')
                self.emit(f'String {self.jname(name)} = "{escaped}";')
            elif tag == "ARRAY_DECIMAL":
                _, name, total, frac, sign, size = d
                self.array_types[name] = ("DECIMAL", total, frac, sign, size)
                self.emit(f"long[] {self.jname(name)} = new long[{size}];")
            elif tag == "CONST88":
                _, cname, parent, condop, operand = d
                self.const88[cname] = (parent, condop, operand)
            else:
                raise CMIREmitError(f"unknown decl {d!r}")

    def process_stmts(self, stmts):
        for s in stmts:
            self.process_stmt(s)

    def process_stmt(self, s):
        tag = s[0]
        if tag == "MOVE":
            op, target = s[1], s[2]
            self.emit(f"{self.jname(target)} = {self.jop(op)};")
        elif tag == "ADD":
            op, target = s[1], s[2]
            self.emit(f"{self.jname(target)} = {self.jname(target)} + {self.jop(op)};")
        elif tag == "SUBTRACT":
            op, target = s[1], s[2]
            self.emit(f"{self.jname(target)} = {self.jname(target)} - {self.jop(op)};")
        elif tag == "MULTIPLY":
            target, op = s[1], s[2]
            self.emit(f"{self.jname(target)} = {self.jname(target)} * {self.jop(op)};")
        elif tag == "DIVIDE":
            _, target, op, quotient, remainder = s
            if quotient:
                self.emit(f"{self.jname(quotient)} = {self.jname(target)} / {self.jop(op)};")
                if remainder:
                    self.emit(f"{self.jname(remainder)} = {self.jname(target)} % {self.jop(op)};")
            else:
                self.emit(f"{self.jname(target)} = {self.jname(target)} / {self.jop(op)};")
        elif tag == "COMPUTE":
            _, target, expr = s
            self.emit(f"{self.jname(target)} = {self.jexpr(expr)};")
        elif tag == "DISPLAY":
            self.emit(f"System.out.println({self.jfmt_display(s[1])});")
        elif tag == "DISPLAY_LIST":
            parts = " + ".join(self.jfmt_display(it) for it in s[1])
            self.emit(f"System.out.println({parts});")
        elif tag == "IF":
            _, cond, then_stmts, else_stmts = s
            self.emit(f"if ({self.jcond(cond)}) {{")
            self.indent += 4
            self.process_stmts(then_stmts)
            self.indent -= 4
            if else_stmts:
                self.emit("} else {")
                self.indent += 4
                self.process_stmts(else_stmts)
                self.indent -= 4
            self.emit("}")
        elif tag == "EVALUATE":
            _, op, whens, other = s
            first = True
            for when_op, body in whens:
                kw = "if" if first else "else if"
                first = False
                cond_str = self.jeq(op, when_op)
                self.emit(f"{kw} ({cond_str}) {{")
                self.indent += 4
                self.process_stmts(body)
                self.indent -= 4
                self.emit("}")
            if other:
                self.emit("else {")
                self.indent += 4
                self.process_stmts(other)
                self.indent -= 4
                self.emit("}")
        elif tag == "EVALUATE_TRUE":
            _, whens, other = s
            first = True
            for cond, body in whens:
                kw = "if" if first else "else if"
                first = False
                self.emit(f"{kw} ({self.jcond(cond)}) {{")
                self.indent += 4
                self.process_stmts(body)
                self.indent -= 4
                self.emit("}")
            if other:
                self.emit("else {")
                self.indent += 4
                self.process_stmts(other)
                self.indent -= 4
                self.emit("}")
        elif tag == "PERFORM_TIMES":
            _, op, body = s
            loopvar = f"_i{self.indent}"
            self.emit(f"for (long {loopvar} = 0; {loopvar} < {self.jop(op)}; {loopvar}++) {{")
            self.indent += 4
            self.process_stmts(body)
            self.indent -= 4
            self.emit("}")
        elif tag == "PERFORM_VARYING":
            _, var, from_op, by_op, cond, body = s
            jv = self.jname(var)
            self.emit(f"{jv} = {self.jop(from_op)};")
            self.emit(f"while (!({self.jcond(cond)})) {{")
            self.indent += 4
            self.process_stmts(body)
            self.emit(f"{jv} = {jv} + {self.jop(by_op)};")
            self.indent -= 4
            self.emit("}")
        elif tag == "PERFORM":
            raise CMIREmitError("PERFORM <paragraph> (named-paragraph call) not needed/supported by any of the 100 dataset pairs - explicit OPEN required upstream if used")
        elif tag == "ARRAY_GET":
            _, arr, idx, target = s
            self.emit(f"{self.jname(target)} = {self.jname(arr)}[(int)({self.jop(idx)}) - 1];")
        elif tag == "ARRAY_SET":
            _, arr, idx, val = s
            self.emit(f"{self.jname(arr)}[(int)({self.jop(idx)}) - 1] = {self.jop(val)};")
        elif tag == "STOP":
            pass  # end of main(); nothing to emit (no explicit COBOL STOP RUN equivalent needed in Java main)
        elif tag == "OPEN":
            raise CMIREmitError(f"JAVA_EMIT FAIL: program contains an OPEN node (reason={s[1]!r}) - not translatable by design")
        else:
            raise CMIREmitError(f"unknown stmt {s!r}")

    def jeq(self, op, when_op):
        """EVALUATE <op> WHEN <when_op> -> equality test, honoring STRING vs numeric."""
        if op[0] == "STRING" or when_op[0] == "STRING":
            return f"{self.jop(op)}.equals({self.jop(when_op)})"
        return f"{self.jop(op)} == {self.jop(when_op)}"

    def jfmt_display(self, op):
        if op[0] == "STRING":
            return self.jop(op)
        if op[0] == "INT":
            return f'"{op[1]}"'
        if op[0] == "VAR":
            name = op[1]
            if name in self.var_types:
                vt = self.var_types[name]
                if vt[0] == "STRING":
                    length = vt[1]
                    return f'String.format("%-{length}s", {self.jname(name)})'
                _, total, frac, sign = vt
                if sign == "SIGNED":
                    return (f'((({self.jname(name)}) < 0 ? "-" : "+") + '
                            f'String.format("%0{total}d", Math.abs({self.jname(name)})))')
                return f'String.format("%0{total}d", {self.jname(name)})'
            raise CMIREmitError(f"DISPLAY of undeclared VAR {name!r}")
        raise CMIREmitError(f"unsupported DISPLAY operand {op!r}")

    def generate(self):
        class_name = pascal_case(self.name)
        self.emit_class_name = class_name
        self.process_decls()
        body_lines = list(self.lines)
        self.lines = []
        self.process_stmts(self.stmts)
        stmt_lines = self.lines
        out = [f"public class {class_name} {{", "    public static void main(String[] args) {"]
        out.extend(body_lines)
        out.append("")
        out.extend(stmt_lines)
        out.append("    }")
        out.append("}")
        return "\n".join(out) + "\n"


def emit_java(cmir_text):
    """Returns (java_source, class_name). Raises CMIRParseError or CMIREmitError."""
    ast = parse(cmir_text)
    e = Emitter(ast)
    java = e.generate()
    return java, e.emit_class_name


if __name__ == "__main__":
    src = sys.stdin.read()
    java, cname = emit_java(src)
    print(java, end="")
