#!/usr/bin/env python3
"""
CMIR v0.1 canonicalizer - deterministic, AI-free (Bootstrap Step B3).
Serializes a parsed AST (see cmir_parser.py) back into canonical CMIR
text. canonicalize(parse(x)) is idempotent by construction: this module
always emits the exact same token sequence for a given AST, so
re-parsing and re-canonicalizing produces byte-identical text (verified
for all 100 reference pairs before any model training, per instructions
section 18/26).
"""
from cmir_parser import parse


def fmt_operand(op):
    kind = op[0]
    if kind == "VAR":
        return f"VAR {op[1]}"
    if kind == "INT":
        return f"INT {op[1]}"
    if kind == "DECIMAL":
        return f"DECIMAL {op[1]}"
    if kind == "STRING":
        return f'STRING "{op[1]}"'
    if kind == "ARR":
        return f"ARR {op[1]} INDEX {fmt_operand(op[2])}"
    raise ValueError(f"unknown operand {op!r}")


def fmt_cond(cond):
    if cond[0] == "TRUE_88":
        return f"TRUE_88 {cond[1]}"
    if cond[0] == "NOT_88":
        return f"NOT_88 {cond[1]}"
    if cond[0] == "COND":
        return f"{cond[1]} {fmt_operand(cond[2])} {fmt_operand(cond[3])}"
    raise ValueError(f"unknown cond {cond!r}")


def fmt_expr(expr):
    if expr[0] == "EXPR_OP":
        return f"( {expr[1]} {fmt_expr(expr[2])} {fmt_expr(expr[3])} )"
    return fmt_operand(expr)


def fmt_decl(decl):
    tag = decl[0]
    if tag == "VAR_DECIMAL":
        _, name, total, frac, sign, init = decl
        line = f"VAR {name} DECIMAL {total} {frac} {sign}"
        if init:
            if init[0] == "INIT_INT":
                line += f" INIT_INT {init[1]}"
            else:
                line += f" INIT_DECIMAL {init[1]}"
        return line
    if tag == "VAR_STRING":
        _, name, length, init = decl
        line = f"VAR {name} STRING {length}"
        if init:
            line += f' INIT_STRING "{init[1]}"'
        return line
    if tag == "ARRAY_DECIMAL":
        _, name, total, frac, sign, size = decl
        return f"ARRAY {name} DECIMAL {total} {frac} {sign} SIZE {size}"
    if tag == "CONST88":
        _, name, parent, condop, operand = decl
        return f"CONST88 {name} PARENT {parent} {condop} {fmt_operand(operand)}"
    raise ValueError(f"unknown decl {decl!r}")


def fmt_stmt(stmt, lines):
    tag = stmt[0]
    if tag == "MOVE":
        lines.append(f"MOVE {fmt_operand(stmt[1])} TO VAR {stmt[2]}")
    elif tag == "ADD":
        lines.append(f"ADD {fmt_operand(stmt[1])} TO VAR {stmt[2]}")
    elif tag == "SUBTRACT":
        lines.append(f"SUBTRACT {fmt_operand(stmt[1])} FROM VAR {stmt[2]}")
    elif tag == "MULTIPLY":
        lines.append(f"MULTIPLY VAR {stmt[1]} BY {fmt_operand(stmt[2])}")
    elif tag == "DIVIDE":
        _, target, op, quotient, remainder = stmt
        line = f"DIVIDE VAR {target} BY {fmt_operand(op)}"
        if quotient:
            line += f" GIVING VAR {quotient}"
            if remainder:
                line += f" REMAINDER VAR {remainder}"
        lines.append(line)
    elif tag == "COMPUTE":
        lines.append(f"COMPUTE VAR {stmt[1]} EXPR {fmt_expr(stmt[2])}")
    elif tag == "DISPLAY":
        lines.append(f"DISPLAY {fmt_operand(stmt[1])}")
    elif tag == "DISPLAY_LIST":
        items = stmt[1]
        lines.append(f"DISPLAY_LIST {len(items)}")
        for it in items:
            lines.append(f"DISPLAY_ITEM {fmt_operand(it)}")
        lines.append("END_DISPLAY_LIST")
    elif tag == "IF":
        _, cond, then_stmts, else_stmts = stmt
        lines.append(f"IF {fmt_cond(cond)}")
        for s in then_stmts:
            fmt_stmt(s, lines)
        if else_stmts:
            lines.append("ELSE")
            for s in else_stmts:
                fmt_stmt(s, lines)
        lines.append("END_IF")
    elif tag == "EVALUATE":
        _, op, whens, other = stmt
        lines.append(f"EVALUATE {fmt_operand(op)}")
        for when_op, body in whens:
            lines.append(f"WHEN {fmt_operand(when_op)}")
            for s in body:
                fmt_stmt(s, lines)
        if other:
            lines.append("WHEN_OTHER")
            for s in other:
                fmt_stmt(s, lines)
        lines.append("END_EVALUATE")
    elif tag == "EVALUATE_TRUE":
        _, whens, other = stmt
        lines.append("EVALUATE_TRUE")
        for cond, body in whens:
            lines.append(f"WHEN {fmt_cond(cond)}")
            for s in body:
                fmt_stmt(s, lines)
        if other:
            lines.append("WHEN_OTHER")
            for s in other:
                fmt_stmt(s, lines)
        lines.append("END_EVALUATE")
    elif tag == "PERFORM_TIMES":
        _, op, body = stmt
        lines.append(f"PERFORM_TIMES {fmt_operand(op)}")
        for s in body:
            fmt_stmt(s, lines)
        lines.append("END_PERFORM")
    elif tag == "PERFORM_VARYING":
        _, var, from_op, by_op, cond, body = stmt
        lines.append(f"PERFORM_VARYING VAR {var} FROM {fmt_operand(from_op)} BY {fmt_operand(by_op)} UNTIL {fmt_cond(cond)}")
        for s in body:
            fmt_stmt(s, lines)
        lines.append("END_PERFORM")
    elif tag == "PERFORM":
        lines.append(f"PERFORM {stmt[1]}")
    elif tag == "ARRAY_GET":
        _, arr, idx, target = stmt
        lines.append(f"ARRAY_GET VAR {arr} INDEX {fmt_operand(idx)} INTO VAR {target}")
    elif tag == "ARRAY_SET":
        _, arr, idx, val = stmt
        lines.append(f"ARRAY_SET VAR {arr} INDEX {fmt_operand(idx)} FROM {fmt_operand(val)}")
    elif tag == "STOP":
        lines.append("STOP")
    elif tag == "OPEN":
        lines.append(f"OPEN {stmt[1]}")
    else:
        raise ValueError(f"unknown stmt {stmt!r}")


def canonicalize_ast(ast):
    _, name, decls, stmts = ast
    lines = ["CMIR_VERSION 0.1", f"PROGRAM {name}", ""]
    for d in decls:
        lines.append(fmt_decl(d))
    if decls:
        lines.append("")
    for s in stmts:
        fmt_stmt(s, lines)
    lines.append("")
    lines.append("END_PROGRAM")
    return "\n".join(lines) + "\n"


def canonicalize(text):
    """canonicalize(text) = fmt(parse(text)). Raises CMIRParseError if text is invalid."""
    ast = parse(text)
    return canonicalize_ast(ast)


if __name__ == "__main__":
    import sys
    src = sys.stdin.read()
    print(canonicalize(src), end="")
