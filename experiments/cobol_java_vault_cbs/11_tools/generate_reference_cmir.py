#!/usr/bin/env python3
"""
Deterministic, AI-free COBOL -> CMIR v0.1 extractor for the 100 Step B2
dataset pairs (Bootstrap Step B3, instructions section 19 second-choice
method: "COBOL -> deterministic restricted COBOL parser -> CMIR").

This does NOT read any .java file. It reads only Input.cob (source COBOL,
already oracle-verified in Step B2) and produces reference.cmir. It only
understands the restricted COBOL subset actually used across the 100
dataset pairs (enumerated by direct inspection before writing this
parser - see Bootstrap Step B3 report section 2). Anything outside that
subset raises CMIRExtractError rather than guessing.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from cmir_canonicalizer import canonicalize_ast  # noqa: E402


class CMIRExtractError(Exception):
    pass


TOKEN_RE = re.compile(r'"[^"]*"|[A-Za-z][A-Za-z0-9-]*\([A-Za-z0-9-]+\)|\(|\)|[^\s()]+')


def tokenize_cobol(text):
    """Tokenize COBOL free-format text into a flat list of ('WORD', tok)
    or ('STR', literal) tuples, stripping *> comments, blank lines, and
    trailing statement-terminating periods attached to bare words."""
    tokens = []
    for raw in text.splitlines():
        line = raw
        idx = line.find("*>")
        if idx != -1:
            line = line[:idx]
        line = line.strip()
        if not line:
            continue
        for m in TOKEN_RE.finditer(line):
            tok = m.group(0)
            if tok.startswith('"'):
                tokens.append(("STR", tok[1:-1]))
            else:
                if tok.endswith(".") and len(tok) > 1:
                    tok = tok[:-1]
                elif tok == ".":
                    continue
                tokens.append(("WORD", tok.upper()))
    return tokens


class TS:
    def __init__(self, tokens):
        self.t = tokens
        self.i = 0

    def peek(self):
        return self.t[self.i] if self.i < len(self.t) else None

    def peek_word(self):
        p = self.peek()
        return p[1] if p and p[0] == "WORD" else None

    def next(self):
        v = self.t[self.i]
        self.i += 1
        return v

    def expect(self, word):
        v = self.next()
        if v != ("WORD", word):
            raise CMIRExtractError(f"expected {word!r}, got {v!r} at {self.i - 1}")


def split_divisions(cobol_text):
    up = cobol_text.upper()
    ws_idx = up.find("WORKING-STORAGE SECTION")
    pd_idx = up.find("PROCEDURE DIVISION")
    if ws_idx == -1 or pd_idx == -1:
        raise CMIRExtractError("missing WORKING-STORAGE SECTION or PROCEDURE DIVISION")
    ws_text = cobol_text[ws_idx:pd_idx]
    # skip to end of the PROCEDURE DIVISION header line (may have USING clause - none in this dataset)
    proc_header_end = cobol_text.find("\n", pd_idx)
    proc_text = cobol_text[proc_header_end + 1:]
    program_id_m = re.search(r"PROGRAM-ID\.\s*([A-Za-z0-9-]+)", cobol_text, re.IGNORECASE)
    if not program_id_m:
        raise CMIRExtractError("missing PROGRAM-ID")
    return program_id_m.group(1), ws_text, proc_text


PIC_RE = re.compile(r"PIC(?:TURE)?\s+(S?)9\((\d+)\)|PIC(?:TURE)?\s+(S?)9\((\d+)\)V9\((\d+)\)|PIC(?:TURE)?\s+X\((\d+)\)")


def parse_working_storage(ws_text):
    """Returns (decls: list of CMIR decl tuples, ) using a line-based scan
    (declarations in this dataset are always fully on one line)."""
    decls = []
    current_01 = None  # name of the most recent 01-level VAR (for 88-level parenting)
    for raw in ws_text.splitlines():
        line = raw.strip()
        idx = line.find("*>")
        if idx != -1:
            line = line[:idx].strip()
        if not line or line.upper().startswith("WORKING-STORAGE"):
            continue
        if line.endswith("."):
            line = line[:-1]
        m = re.match(r"^(01|05|88)\s+([A-Za-z0-9-]+)\s*(.*)$", line, re.IGNORECASE)
        if not m:
            continue  # e.g. a bare group header handled implicitly
        level, name, rest = m.group(1), m.group(2), m.group(3).strip()

        if level == "88":
            val_m = re.search(r'VALUE\s+"([^"]*)"', rest, re.IGNORECASE)
            if not val_m:
                raise CMIRExtractError(f"unsupported 88-level clause: {line!r}")
            if current_01 is None:
                raise CMIRExtractError(f"88-level {name} has no parent 01-level VAR")
            decls.append(("CONST88", name, current_01, "EQ", ("STRING", val_m.group(1))))
            continue

        pic_m = re.search(r"PIC(?:TURE)?\s+(\S+)", rest, re.IGNORECASE)
        occurs_m = re.search(r"OCCURS\s+(\d+)\s+TIMES", rest, re.IGNORECASE)
        value_m = re.search(r'VALUE\s+"([^"]*)"|VALUE\s+(-?\d+)', rest, re.IGNORECASE)

        if pic_m is None:
            if level == "01":
                current_01 = name  # bare group header (e.g. "01 WS-NUMS.")
            continue

        pic = pic_m.group(1).upper()
        pic_x = re.match(r"X\((\d+)\)", pic)
        pic_s9v9 = re.match(r"(S?)9\((\d+)\)V9\((\d+)\)", pic)
        pic_9 = re.match(r"(S?)9\((\d+)\)", pic)

        if pic_x:
            length = int(pic_x.group(1))
            init = None
            if value_m and value_m.group(1) is not None:
                init = ("INIT_STRING", value_m.group(1))
            if level == "05" and occurs_m:
                raise CMIRExtractError("STRING arrays not present/supported in this dataset")
            decls.append(("VAR_STRING", name, length, init))
            if level == "01":
                current_01 = name
        elif pic_s9v9:
            raise CMIRExtractError(f"PIC V (fractional decimal) not used by any of the 100 pairs, extractor does not support it: {line!r}")
        elif pic_9:
            sign = "SIGNED" if pic_9.group(1) == "S" else "UNSIGNED"
            total = int(pic_9.group(2))
            init = None
            if value_m and value_m.group(2) is not None:
                init = ("INIT_INT", int(value_m.group(2)))
            if level == "05" and occurs_m:
                decls.append(("ARRAY_DECIMAL", name, total, 0, sign, int(occurs_m.group(1))))
            else:
                decls.append(("VAR_DECIMAL", name, total, 0, sign, init))
                if level == "01":
                    current_01 = name
        else:
            raise CMIRExtractError(f"unsupported PIC clause: {pic!r} in line {line!r}")
    return decls


def parse_operand_tok(ts, var_names, array_names):
    tok = ts.peek()
    if tok is None:
        raise CMIRExtractError("unexpected end of tokens parsing operand")
    if tok[0] == "STR":
        ts.next()
        return ("STRING", tok[1])
    word = tok[1]
    arr_m = re.match(r"^([A-Za-z0-9-]+)\((.+)\)$", word)
    if word in array_names:
        # ARRAY-NAME(idx) as two tokens: NAME then next token starts with "("? Not our case -
        pass
    if re.fullmatch(r"-?\d+", word):
        ts.next()
        return ("INT", int(word))
    # NAME(INDEX) may appear as single token e.g. WS-NUM(WS-I) or WS-NUM(1)
    m = re.match(r"^([A-Za-z0-9-]+)\(([A-Za-z0-9-]+)\)$", word)
    if m and m.group(1) in array_names:
        ts.next()
        idx_raw = m.group(2)
        if re.fullmatch(r"-?\d+", idx_raw):
            idx_operand = ("INT", int(idx_raw))
        else:
            idx_operand = ("VAR", idx_raw)
        return ("ARR", m.group(1), idx_operand)
    if word in var_names or word in array_names or re.match(r"^[A-Za-z][A-Za-z0-9-]*$", word):
        ts.next()
        return ("VAR", word)
    raise CMIRExtractError(f"cannot parse operand token {word!r}")


def parse_cond_toks(ts, var_names, array_names, const88_names):
    """Parses one of: <NAME> (bare 88 test) | <operand> <relop-word> <operand>"""
    save = ts.i
    first_word = ts.peek_word()
    if first_word in const88_names:
        ts.next()
        return ("TRUE_88", first_word)
    op1 = parse_operand_tok(ts, var_names, array_names)
    relop_word = ts.next()
    relop_map = {"=": "EQ", ">": "GT", "<": "LT", ">=": "GE", "<=": "LE"}
    if relop_word[0] != "WORD" or relop_word[1] not in relop_map:
        raise CMIRExtractError(f"expected relational operator, got {relop_word!r}")
    op2 = parse_operand_tok(ts, var_names, array_names)
    return ("COND", relop_map[relop_word[1]], op1, op2)


def parse_stmts(ts, stop_words, ctx):
    stmts = []
    while True:
        w = ts.peek_word()
        if w is None or w in stop_words:
            return stmts
        stmts.append(parse_stmt(ts, ctx))


def parse_stmt(ts, ctx):
    var_names, array_names, const88_names = ctx
    kw = ts.next()
    assert kw[0] == "WORD"
    kw = kw[1]

    if kw == "MOVE":
        op = parse_operand_tok(ts, var_names, array_names)
        ts.expect("TO")
        target_tok = ts.next()
        m = re.match(r"^([A-Za-z0-9-]+)\(([A-Za-z0-9-]+)\)$", target_tok[1])
        if m:
            idx = ("INT", int(m.group(2))) if re.fullmatch(r"-?\d+", m.group(2)) else ("VAR", m.group(2))
            return ("ARRAY_SET", m.group(1), idx, op)
        return ("MOVE", op, target_tok[1])

    if kw == "ADD":
        operands = [parse_operand_tok(ts, var_names, array_names)]
        while ts.peek_word() not in ("TO", "GIVING"):
            operands.append(parse_operand_tok(ts, var_names, array_names))
        if ts.peek_word() == "TO":
            ts.next()
            target = ts.next()[1]
            if ts.peek_word() == "GIVING":
                ts.next()
                dest = ts.next()[1]
                expr = operands[0]
                for extra in operands[1:] + [("VAR", target)]:
                    expr = ("EXPR_OP", "ADD", expr, extra)
                # ADD a TO b GIVING c  => c = b + a
                expr = ("EXPR_OP", "ADD", ("VAR", target), operands[0])
                return ("COMPUTE", dest, expr)
            assert len(operands) == 1
            return ("ADD", operands[0], target)
        ts.expect("GIVING")
        dest = ts.next()[1]
        expr = operands[0]
        for extra in operands[1:]:
            expr = ("EXPR_OP", "ADD", expr, extra)
        return ("COMPUTE", dest, expr)

    if kw == "SUBTRACT":
        op = parse_operand_tok(ts, var_names, array_names)
        ts.expect("FROM")
        target = ts.next()[1]
        if ts.peek_word() == "GIVING":
            ts.next()
            dest = ts.next()[1]
            return ("COMPUTE", dest, ("EXPR_OP", "SUB", ("VAR", target), op))
        return ("SUBTRACT", op, target)

    if kw == "MULTIPLY":
        op1 = parse_operand_tok(ts, var_names, array_names)
        ts.expect("BY")
        op2_tok = ts.next()[1]
        if ts.peek_word() == "GIVING":
            ts.next()
            dest = ts.next()[1]
            return ("COMPUTE", dest, ("EXPR_OP", "MUL", op1, ("VAR", op2_tok) if not re.fullmatch(r"-?\d+", op2_tok) else ("INT", int(op2_tok))))
        # no GIVING: target is op2 (the identifier after BY); accumulate target = target * op1
        return ("MULTIPLY", op2_tok, op1)

    if kw == "DIVIDE":
        op1_tok = ts.next()
        op1 = ("VAR", op1_tok[1]) if op1_tok[0] == "WORD" and not re.fullmatch(r"-?\d+", op1_tok[1]) else \
              (("INT", int(op1_tok[1])) if op1_tok[0] == "WORD" else ("STRING", op1_tok[1]))
        kw2 = ts.next()[1]
        if kw2 == "INTO":
            target = ts.next()[1]
            return ("DIVIDE", target, op1, None, None)
        elif kw2 == "BY":
            # COBOL "DIVIDE <dividend> BY <divisor> GIVING <quotient>":
            # op1 (parsed before BY) is the DIVIDEND; the token after BY is
            # the DIVISOR. Do not swap them - target must stay the dividend.
            divisor_tok = ts.next()
            divisor = ("VAR", divisor_tok[1]) if not re.fullmatch(r"-?\d+", divisor_tok[1]) else ("INT", int(divisor_tok[1]))
            if op1[0] != "VAR":
                raise CMIRExtractError(f"DIVIDE dividend must be a variable, got {op1!r}")
            target = op1[1]
            quotient = None
            remainder = None
            if ts.peek_word() == "GIVING":
                ts.next()
                quotient = ts.next()[1]
                if ts.peek_word() == "REMAINDER":
                    ts.next()
                    remainder = ts.next()[1]
            return ("DIVIDE", target, divisor, quotient, remainder)
        raise CMIRExtractError(f"expected INTO/BY after DIVIDE operand, got {kw2!r}")

    if kw == "COMPUTE":
        target = ts.next()[1]
        ts.expect("=")
        expr = parse_arith_expr(ts, var_names, array_names)
        return ("COMPUTE", target, expr)

    if kw == "DISPLAY":
        op = parse_operand_tok(ts, var_names, array_names)
        return ("DISPLAY", op)

    if kw == "IF":
        cond = parse_cond_toks(ts, var_names, array_names, const88_names)
        then_stmts = parse_stmts(ts, {"ELSE", "END-IF"}, ctx)
        else_stmts = []
        if ts.peek_word() == "ELSE":
            ts.next()
            else_stmts = parse_stmts(ts, {"END-IF"}, ctx)
        ts.expect("END-IF")
        return ("IF", cond, tuple(then_stmts), tuple(else_stmts))

    if kw == "EVALUATE":
        first = ts.peek_word()
        if first == "TRUE":
            ts.next()
            whens = []
            while ts.peek_word() == "WHEN":
                ts.next()
                if ts.peek_word() == "OTHER":
                    break
                cond = parse_cond_toks(ts, var_names, array_names, const88_names)
                body = parse_stmts(ts, {"WHEN", "END-EVALUATE"}, ctx)
                whens.append((cond, tuple(body)))
            other = ()
            if ts.peek_word() == "WHEN":
                # consumed WHEN, now check OTHER
                pass
            if ts.peek_word() == "OTHER":
                ts.next()
                other = tuple(parse_stmts(ts, {"END-EVALUATE"}, ctx))
            ts.expect("END-EVALUATE")
            return ("EVALUATE_TRUE", tuple(whens), other)
        else:
            eval_op = parse_operand_tok(ts, var_names, array_names)
            whens = []
            other = ()
            while ts.peek_word() == "WHEN":
                ts.next()
                if ts.peek_word() == "OTHER":
                    ts.next()
                    other = tuple(parse_stmts(ts, {"END-EVALUATE"}, ctx))
                    break
                when_op = parse_operand_tok(ts, var_names, array_names)
                body = parse_stmts(ts, {"WHEN", "END-EVALUATE"}, ctx)
                whens.append((when_op, tuple(body)))
            ts.expect("END-EVALUATE")
            return ("EVALUATE", eval_op, tuple(whens), other)

    if kw == "PERFORM":
        nxt = ts.peek_word()
        if nxt == "VARYING":
            ts.next()
            var = ts.next()[1]
            ts.expect("FROM")
            from_op = parse_operand_tok(ts, var_names, array_names)
            ts.expect("BY")
            by_op = parse_operand_tok(ts, var_names, array_names)
            ts.expect("UNTIL")
            cond = parse_cond_toks(ts, var_names, array_names, const88_names)
            body = parse_stmts(ts, {"END-PERFORM"}, ctx)
            ts.expect("END-PERFORM")
            return ("PERFORM_VARYING", var, from_op, by_op, cond, tuple(body))
        else:
            n_tok = ts.next()
            n_operand = ("INT", int(n_tok[1])) if re.fullmatch(r"-?\d+", n_tok[1]) else ("VAR", n_tok[1])
            ts.expect("TIMES")
            body = parse_stmts(ts, {"END-PERFORM"}, ctx)
            ts.expect("END-PERFORM")
            return ("PERFORM_TIMES", n_operand, tuple(body))

    if kw == "STOP":
        ts.expect("RUN")
        return ("STOP",)

    raise CMIRExtractError(f"unsupported statement keyword {kw!r} at token {ts.i - 1}")


def parse_arith_expr(ts, var_names, array_names):
    """Infix expression parser for COMPUTE ... = <infix expr>, producing
    a canonical fully-parenthesized EXPR_OP tree. Handles + - with left
    associativity and * / with higher precedence, and parenthesized
    sub-expressions, matching the small subset actually used in the 100
    dataset COMPUTE statements."""
    return parse_add_sub(ts, var_names, array_names)


def parse_add_sub(ts, var_names, array_names):
    left = parse_mul_div(ts, var_names, array_names)
    while ts.peek_word() in ("+", "-"):
        op_tok = ts.next()[1]
        right = parse_mul_div(ts, var_names, array_names)
        left = ("EXPR_OP", "ADD" if op_tok == "+" else "SUB", left, right)
    return left


def parse_mul_div(ts, var_names, array_names):
    left = parse_atom(ts, var_names, array_names)
    while ts.peek_word() in ("*", "/"):
        op_tok = ts.next()[1]
        right = parse_atom(ts, var_names, array_names)
        left = ("EXPR_OP", "MUL" if op_tok == "*" else "DIV", left, right)
    return left


def parse_atom(ts, var_names, array_names):
    if ts.peek_word() == "(":
        ts.next()
        expr = parse_add_sub(ts, var_names, array_names)
        ts.expect(")")
        return expr
    return parse_operand_tok(ts, var_names, array_names)


def extract_cmir(cobol_text):
    """Main entry point: COBOL source text -> canonical CMIR text."""
    program_id, ws_text, proc_text = split_divisions(cobol_text)
    decls = parse_working_storage(ws_text)

    var_names = {d[1] for d in decls if d[0] in ("VAR_DECIMAL", "VAR_STRING")}
    array_names = {d[1] for d in decls if d[0] == "ARRAY_DECIMAL"}
    const88_names = {d[1] for d in decls if d[0] == "CONST88"}

    tokens = tokenize_cobol(proc_text)
    ts = TS(tokens)
    ctx = (var_names, array_names, const88_names)
    stmts = parse_stmts(ts, set(), ctx)
    if ts.peek() is not None:
        raise CMIRExtractError(f"trailing tokens after parse: {ts.t[ts.i:ts.i+5]}")

    ast = ("PROGRAM", program_id, tuple(decls), tuple(stmts))
    return canonicalize_ast(ast), ast
