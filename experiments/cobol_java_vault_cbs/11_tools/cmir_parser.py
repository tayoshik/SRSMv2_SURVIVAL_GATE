#!/usr/bin/env python3
"""
CMIR v0.1 parser - deterministic, AI-free (Bootstrap Step B3, see
13_cmir/CMIR_V0_1_SPEC.md). Tokenizes the whole document (respecting
double-quoted string literals), then recursive-descent parses into a
nested-tuple AST. Invalid input raises CMIRParseError; nothing is
silently guessed or auto-corrected (instructions section 17/37).

AST representation: every node is a tuple whose first element is a
string tag, e.g. ("VAR", "WS-A"), ("IF", cond, then_stmts, else_stmts).
Tuples are used (not classes) so AST equality, hashing, and JSON-ish
serialization are trivial and exact - needed for CMIR_CANONICAL_EXACT_MATCH
and node-level F1 metrics in Bootstrap Step B3.
"""
import re


class CMIRParseError(Exception):
    pass


CONDOPS = {"EQ", "NE", "GT", "GE", "LT", "LE"}
BLOCK_ENDERS = {"END_IF", "END_EVALUATE", "END_PERFORM", "END_DISPLAY_LIST", "END_PROGRAM"}


def tokenize(text):
    tokens = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        i = 0
        n = len(line)
        while i < n:
            if line[i] == " ":
                i += 1
                continue
            if line[i] == '"':
                j = line.find('"', i + 1)
                if j == -1:
                    raise CMIRParseError(f"unterminated string literal: {line!r}")
                tokens.append(('STRLIT', line[i + 1:j]))
                i = j + 1
                continue
            j = i
            while j < n and line[j] != " ":
                j += 1
            tokens.append(('WORD', line[i:j]))
            i = j
    return tokens


class TokenStream:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0

    def peek(self):
        if self.pos >= len(self.tokens):
            return None
        return self.tokens[self.pos]

    def peek_word(self):
        t = self.peek()
        return t[1] if t and t[0] == 'WORD' else None

    def next(self):
        if self.pos >= len(self.tokens):
            raise CMIRParseError("unexpected end of input")
        t = self.tokens[self.pos]
        self.pos += 1
        return t

    def expect_word(self, word):
        t = self.next()
        if t[0] != 'WORD' or t[1] != word:
            raise CMIRParseError(f"expected {word!r}, got {t!r} at token {self.pos - 1}")
        return t[1]

    def next_word(self):
        t = self.next()
        if t[0] != 'WORD':
            raise CMIRParseError(f"expected a bare word, got string literal {t[1]!r}")
        return t[1]

    def next_strlit(self):
        t = self.next()
        if t[0] != 'STRLIT':
            raise CMIRParseError(f"expected a string literal, got {t!r}")
        return t[1]

    def next_int(self):
        w = self.next_word()
        if not re.fullmatch(r"-?\d+", w):
            raise CMIRParseError(f"expected integer, got {w!r}")
        return int(w)


def parse_operand(ts):
    kind = ts.next_word()
    if kind == "VAR":
        return ("VAR", ts.next_word())
    if kind == "INT":
        return ("INT", ts.next_int())
    if kind == "DECIMAL":
        w = ts.next_word()
        if not re.fullmatch(r"-?\d+(\.\d+)?", w):
            raise CMIRParseError(f"invalid decimal literal {w!r}")
        return ("DECIMAL", w)
    if kind == "STRING":
        return ("STRING", ts.next_strlit())
    if kind == "ARR":
        name = ts.next_word()
        ts.expect_word("INDEX")
        idx = parse_operand(ts)
        return ("ARR", name, idx)
    raise CMIRParseError(f"expected operand (VAR/INT/DECIMAL/STRING/ARR), got {kind!r}")


def parse_cond(ts):
    kw = ts.peek_word()
    if kw == "TRUE_88":
        ts.next_word()
        return ("TRUE_88", ts.next_word())
    if kw == "NOT_88":
        ts.next_word()
        return ("NOT_88", ts.next_word())
    if kw in CONDOPS:
        ts.next_word()
        op1 = parse_operand(ts)
        op2 = parse_operand(ts)
        return ("COND", kw, op1, op2)
    raise CMIRParseError(f"expected a condition, got {kw!r}")


def parse_expr(ts):
    t = ts.peek()
    if t and t[0] == 'WORD' and t[1] == "(":
        ts.next_word()
        op = ts.next_word()
        if op not in ("ADD", "SUB", "MUL", "DIV"):
            raise CMIRParseError(f"invalid expr op {op!r}")
        left = parse_expr(ts)
        right = parse_expr(ts)
        close = ts.next_word()
        if close != ")":
            raise CMIRParseError(f"expected ')', got {close!r}")
        return ("EXPR_OP", op, left, right)
    return parse_operand(ts)


def parse_stmts_until(ts, stop_words):
    stmts = []
    while True:
        w = ts.peek_word()
        if w is None:
            raise CMIRParseError(f"unexpected end of input, expected one of {stop_words}")
        if w in stop_words:
            return stmts
        stmts.append(parse_stmt(ts))


def parse_stmt(ts):
    kw = ts.next_word()

    if kw == "MOVE":
        op = parse_operand(ts)
        ts.expect_word("TO")
        ts.expect_word("VAR")
        target = ts.next_word()
        return ("MOVE", op, target)

    if kw == "ADD":
        op = parse_operand(ts)
        ts.expect_word("TO")
        ts.expect_word("VAR")
        target = ts.next_word()
        return ("ADD", op, target)

    if kw == "SUBTRACT":
        op = parse_operand(ts)
        ts.expect_word("FROM")
        ts.expect_word("VAR")
        target = ts.next_word()
        return ("SUBTRACT", op, target)

    if kw == "MULTIPLY":
        ts.expect_word("VAR")
        target = ts.next_word()
        ts.expect_word("BY")
        op = parse_operand(ts)
        return ("MULTIPLY", target, op)

    if kw == "DIVIDE":
        ts.expect_word("VAR")
        target = ts.next_word()
        ts.expect_word("BY")
        op = parse_operand(ts)
        quotient = None
        remainder = None
        if ts.peek_word() == "GIVING":
            ts.next_word()
            ts.expect_word("VAR")
            quotient = ts.next_word()
            if ts.peek_word() == "REMAINDER":
                ts.next_word()
                ts.expect_word("VAR")
                remainder = ts.next_word()
        return ("DIVIDE", target, op, quotient, remainder)

    if kw == "COMPUTE":
        ts.expect_word("VAR")
        target = ts.next_word()
        ts.expect_word("EXPR")
        expr = parse_expr(ts)
        return ("COMPUTE", target, expr)

    if kw == "DISPLAY":
        op = parse_operand(ts)
        return ("DISPLAY", op)

    if kw == "DISPLAY_LIST":
        n = ts.next_int()
        items = []
        for _ in range(n):
            ts.expect_word("DISPLAY_ITEM")
            items.append(parse_operand(ts))
        ts.expect_word("END_DISPLAY_LIST")
        return ("DISPLAY_LIST", tuple(items))

    if kw == "IF":
        cond = parse_cond(ts)
        then_stmts = parse_stmts_until(ts, {"ELSE", "END_IF"})
        else_stmts = ()
        if ts.peek_word() == "ELSE":
            ts.next_word()
            else_stmts = tuple(parse_stmts_until(ts, {"END_IF"}))
        ts.expect_word("END_IF")
        return ("IF", cond, tuple(then_stmts), tuple(else_stmts))

    if kw == "EVALUATE":
        op = parse_operand(ts)
        whens = []
        while ts.peek_word() == "WHEN":
            ts.next_word()
            when_op = parse_operand(ts)
            body = parse_stmts_until(ts, {"WHEN", "WHEN_OTHER", "END_EVALUATE"})
            whens.append((when_op, tuple(body)))
        other = ()
        if ts.peek_word() == "WHEN_OTHER":
            ts.next_word()
            other = tuple(parse_stmts_until(ts, {"END_EVALUATE"}))
        ts.expect_word("END_EVALUATE")
        return ("EVALUATE", op, tuple(whens), other)

    if kw == "EVALUATE_TRUE":
        whens = []
        while ts.peek_word() == "WHEN":
            ts.next_word()
            cond = parse_cond(ts)
            body = parse_stmts_until(ts, {"WHEN", "WHEN_OTHER", "END_EVALUATE"})
            whens.append((cond, tuple(body)))
        other = ()
        if ts.peek_word() == "WHEN_OTHER":
            ts.next_word()
            other = tuple(parse_stmts_until(ts, {"END_EVALUATE"}))
        ts.expect_word("END_EVALUATE")
        return ("EVALUATE_TRUE", tuple(whens), other)

    if kw == "PERFORM_TIMES":
        op = parse_operand(ts)
        body = parse_stmts_until(ts, {"END_PERFORM"})
        ts.expect_word("END_PERFORM")
        return ("PERFORM_TIMES", op, tuple(body))

    if kw == "PERFORM_VARYING":
        ts.expect_word("VAR")
        var = ts.next_word()
        ts.expect_word("FROM")
        from_op = parse_operand(ts)
        ts.expect_word("BY")
        by_op = parse_operand(ts)
        ts.expect_word("UNTIL")
        cond = parse_cond(ts)
        body = parse_stmts_until(ts, {"END_PERFORM"})
        ts.expect_word("END_PERFORM")
        return ("PERFORM_VARYING", var, from_op, by_op, cond, tuple(body))

    if kw == "PERFORM":
        name = ts.next_word()
        return ("PERFORM", name)

    if kw == "ARRAY_GET":
        ts.expect_word("VAR")
        arr = ts.next_word()
        ts.expect_word("INDEX")
        idx = parse_operand(ts)
        ts.expect_word("INTO")
        ts.expect_word("VAR")
        target = ts.next_word()
        return ("ARRAY_GET", arr, idx, target)

    if kw == "ARRAY_SET":
        ts.expect_word("VAR")
        arr = ts.next_word()
        ts.expect_word("INDEX")
        idx = parse_operand(ts)
        ts.expect_word("FROM")
        val = parse_operand(ts)
        return ("ARRAY_SET", arr, idx, val)

    if kw == "STOP":
        return ("STOP",)

    if kw == "OPEN":
        reason = ts.next_word()
        return ("OPEN", reason)

    raise CMIRParseError(f"unknown statement keyword {kw!r}")


def parse_decl(ts):
    kw = ts.peek_word()
    if kw == "VAR":
        ts.next_word()
        name = ts.next_word()
        vtype = ts.next_word()
        if vtype == "DECIMAL":
            total = ts.next_int()
            frac = ts.next_int()
            sign = ts.next_word()
            if sign not in ("SIGNED", "UNSIGNED"):
                raise CMIRParseError(f"expected SIGNED/UNSIGNED, got {sign!r}")
            init = None
            nxt = ts.peek_word()
            if nxt == "INIT_INT":
                ts.next_word()
                init = ("INIT_INT", ts.next_int())
            elif nxt == "INIT_DECIMAL":
                ts.next_word()
                w = ts.next_word()
                init = ("INIT_DECIMAL", w)
            return ("VAR_DECIMAL", name, total, frac, sign, init)
        if vtype == "STRING":
            length = ts.next_int()
            init = None
            if ts.peek_word() == "INIT_STRING":
                ts.next_word()
                init = ("INIT_STRING", ts.next_strlit())
            return ("VAR_STRING", name, length, init)
        raise CMIRParseError(f"unknown VAR type {vtype!r}")
    if kw == "ARRAY":
        ts.next_word()
        name = ts.next_word()
        ts.expect_word("DECIMAL")
        total = ts.next_int()
        frac = ts.next_int()
        sign = ts.next_word()
        ts.expect_word("SIZE")
        size = ts.next_int()
        return ("ARRAY_DECIMAL", name, total, frac, sign, size)
    if kw == "CONST88":
        ts.next_word()
        name = ts.next_word()
        ts.expect_word("PARENT")
        parent = ts.next_word()
        condop = ts.next_word()
        if condop not in CONDOPS:
            raise CMIRParseError(f"invalid CONST88 condop {condop!r}")
        operand = parse_operand(ts)
        return ("CONST88", name, parent, condop, operand)
    return None


STMT_KEYWORDS = {"MOVE", "ADD", "SUBTRACT", "MULTIPLY", "DIVIDE", "COMPUTE", "DISPLAY", "DISPLAY_LIST",
                  "IF", "EVALUATE", "EVALUATE_TRUE", "PERFORM_TIMES", "PERFORM_VARYING", "PERFORM",
                  "ARRAY_GET", "ARRAY_SET", "STOP", "OPEN"}


def parse_with_diagnostics(text):
    """Like parse(), but on failure returns diagnostics instead of letting
    the exception propagate: (None, error_message, valid_token_count,
    total_token_count, char_offset_of_valid_prefix). Used only for
    PARTIAL_DIAGNOSTIC metrics (Bootstrap Step B3.1 section 18) - never
    for a repaired/completed parse. Token-to-character offset mapping is
    approximate (sum of consumed tokens' rendered lengths + 1 space each),
    adequate for a diagnostic ratio, not for reconstruction."""
    try:
        tokens = tokenize(text)
    except CMIRParseError as e:
        # Tokenization itself failed (e.g. an odd number of '"' produces an
        # unterminated string literal on garbled model output) - there is
        # no token list to probe a valid prefix over, so report 0/0.
        return None, str(e), 0, 0
    try:
        ast = parse(text)
        return ast, None, len(tokens), len(tokens)
    except CMIRParseError as e:
        # Re-run with a fresh stream to find how far a token-level scan gets
        # (best-effort: position of TokenStream at raise time is not
        # directly observable from the exception, so approximate using a
        # second pass that stops advancing tokens on first structural error)
        valid_count = _probe_valid_prefix_tokens(tokens)
        return None, str(e), valid_count, len(tokens)


def _probe_valid_prefix_tokens(tokens):
    """Binary-search the largest prefix of `tokens` that parses without
    error when END_PROGRAM/closing tokens are appended synthetically is
    NOT attempted (would fabricate structure) - instead this walks forward
    token-by-token re-attempting a full parse of tokens[:k] + a synthetic
    minimal closer, and returns the largest k for which the statement-level
    parse (not full program parse) raises no error up to that point. Kept
    intentionally simple: it re-parses the decl/stmt stream directly."""
    ts = TokenStream(tokens)
    try:
        ts.expect_word("CMIR_VERSION")
        ts.next_word()
        ts.expect_word("PROGRAM")
        ts.next_word()
        while ts.peek_word() in ("VAR", "ARRAY", "CONST88"):
            parse_decl(ts)
        while ts.peek_word() not in ("END_PROGRAM", None):
            parse_stmt(ts)
    except CMIRParseError:
        pass
    return ts.pos


def parse(text):
    """Parse CMIR text into ('PROGRAM', name, decls_tuple, stmts_tuple). Raises CMIRParseError."""
    tokens = tokenize(text)
    ts = TokenStream(tokens)
    ts.expect_word("CMIR_VERSION")
    version = ts.next_word()
    if version != "0.1":
        raise CMIRParseError(f"unsupported CMIR_VERSION {version!r}")
    ts.expect_word("PROGRAM")
    name = ts.next_word()

    decls = []
    while ts.peek_word() in ("VAR", "ARRAY", "CONST88"):
        decls.append(parse_decl(ts))

    stmts = []
    while ts.peek_word() != "END_PROGRAM":
        if ts.peek_word() is None:
            raise CMIRParseError("missing END_PROGRAM")
        stmts.append(parse_stmt(ts))
    ts.expect_word("END_PROGRAM")

    if ts.pos != len(ts.tokens):
        raise CMIRParseError(f"trailing tokens after END_PROGRAM: {ts.tokens[ts.pos:ts.pos+5]}")

    return ("PROGRAM", name, tuple(decls), tuple(stmts))
