# CMIR v0.1 — Canonical Migration Intermediate Representation

**Status: frozen for Bootstrap Step B3.** Do not extend this grammar
beyond what `dataset_b2` (the 100-pair, unchanged-since-Step-B2 dataset)
requires. New syntax needs are recorded as `OPEN <reason_code>` (§9), not
silently added to the grammar.

## 0. Purpose

Step B2 asked SRSM to predict Java source text directly and observed 0%
held-out behavioral equivalence across 90 attempts. CMIR removes
target-language surface realization (braces, semicolons, class/method
syntax, identifier styling) from what the model must predict, so Step B3
can measure semantic-structure generalization in isolation from
Java-surface generation. CMIR is deterministic, line-oriented, and
designed to be parsed and emitted without any AI in the loop — the model
predicts CMIR text; a fixed Python parser/emitter (`11_tools/cmir_*.py`)
turns valid CMIR into Java and turns invalid CMIR into an explicit parse
failure. Nothing is silently repaired.

## 1. Design principles (binding)

1. **Deterministic** — one meaning, one representation. No two IR texts
   may represent the same program differently once canonicalized.
2. **Canonical** — `canonicalize(parse(x))` is a fixed point.
3. **Line-oriented** — one semantic operation per line (with fixed
   multi-line block operators such as `IF`/`END_IF`).
4. **No optional syntax** — every operand is fully spelled out with its
   type tag (`VAR`, `INT`, `DECIMAL`, `STRING`).
5. **No synonyms** — exactly one keyword per operation.
6. **AI-free** — `cmir_parser.py` and `cmir_to_java.py` are ordinary
   deterministic Python; they never call a model.
7. **Whitespace-insensitive nesting** — indentation carries no meaning;
   nesting is tracked by an explicit stack over `IF`/`END_IF`,
   `EVALUATE`/`END_EVALUATE`, `PERFORM_TIMES`/`END_PERFORM`,
   `PERFORM_VARYING`/`END_PERFORM`, `DISPLAY_LIST`/`END_DISPLAY_LIST`.

## 2. Lexical rules

- One instruction per line; blank lines and lines starting with `#` are
  comments and are ignored by the parser (never emitted by the
  canonicalizer).
- Tokens are separated by single spaces. Canonical form uses exactly one
  space between tokens and no trailing whitespace.
- Identifiers (`VAR <name>`) preserve the COBOL name verbatim (e.g.
  `WS-A`), including hyphens.
- String literals are double-quoted; no escape sequences are defined in
  v0.1 (none of the 100 dataset pairs need one) — a literal containing a
  `"` is out of grammar and must be reported as `CMIR_PARSE_FAIL`, not
  guessed at.

## 3. Program structure

```
CMIR_VERSION 0.1
PROGRAM <program-id>

<VAR / ARRAY / CONST88 declarations, zero or more>

<statements, zero or more>

END_PROGRAM
```

## 4. Declarations

```
VAR <name> DECIMAL <total_digits> <fraction_digits> <SIGNED|UNSIGNED> [INIT_INT <value> | INIT_DECIMAL <value>]
VAR <name> STRING <length> [INIT_STRING <value>]
ARRAY <name> DECIMAL <total_digits> <fraction_digits> <SIGNED|UNSIGNED> SIZE <n>
CONST88 <name> PARENT <parent-var> <EQ|NE|GT|GE|LT|LE> <operand>
```

`DECIMAL <d> <f> UNSIGNED` with `f=0` represents COBOL `PIC 9(d)`;
`SIGNED` represents `PIC S9(d)`; `f>0` represents a `PIC 9(d-f)V9(f)` /
`PIC S9(d-f)V9(f)` fixed-point field. `STRING <n>` represents `PIC X(n)`.

## 5. Operands

Every operand is one of:

```
VAR <name>
INT <integer literal>
DECIMAL <decimal literal, digits only, sign optional>
STRING "<literal>"
```

## 6. Statements

```
MOVE <operand> TO VAR <target>

ADD <operand> TO VAR <target>
SUBTRACT <operand> FROM VAR <target>
MULTIPLY VAR <target> BY <operand>
DIVIDE VAR <target> BY <operand>
DIVIDE VAR <target> BY <operand> GIVING VAR <quotient>
DIVIDE VAR <target> BY <operand> GIVING VAR <quotient> REMAINDER VAR <remainder>
COMPUTE VAR <target> EXPR <canonical-expression>

DISPLAY <operand>
DISPLAY_LIST <n>
DISPLAY_ITEM <operand>
  ... (exactly n DISPLAY_ITEM lines)
END_DISPLAY_LIST

STOP
```

`<canonical-expression>` for `COMPUTE` is a fully-parenthesized prefix
expression: `( <op> <expr-or-operand> <expr-or-operand> )` where `<op>` is
one of `ADD SUB MUL DIV`, e.g. COBOL `(A + B) * C` canonicalizes to
`( MUL ( ADD VAR A VAR B ) VAR C )`. This removes any ambiguity from
infix operator precedence/associativity, which free-format COBOL
`COMPUTE` otherwise carries.

## 7. Conditionals

```
IF <cond>
<statements>
END_IF

IF <cond>
<statements>
ELSE
<statements>
END_IF
```

`<cond>` is `<EQ|NE|GT|GE|LT|LE> <operand> <operand>` (e.g.
`GT VAR WS-A INT 10`), or `TRUE_88 <const88-name>` /
`NOT_88 <const88-name>` for an 88-level condition-name test. Nesting is
arbitrary; each `IF` must have exactly one matching `END_IF`.

## 8. EVALUATE, PERFORM, arrays

```
EVALUATE <operand>
WHEN <operand>
<statements>
WHEN <operand>
<statements>
WHEN_OTHER
<statements>
END_EVALUATE

EVALUATE_TRUE
WHEN <cond>
<statements>
WHEN_OTHER
<statements>
END_EVALUATE

PERFORM_TIMES <operand>
<statements>
END_PERFORM

PERFORM_VARYING VAR <name> FROM <operand> BY <operand> UNTIL <cond>
<statements>
END_PERFORM

ARRAY_GET VAR <array> INDEX <operand> INTO VAR <target>
ARRAY_SET VAR <array> INDEX <operand> FROM <operand>
```

`EVALUATE_TRUE` covers COBOL's `EVALUATE TRUE / WHEN <condition>` form
(used when the WHEN clauses are conditions, not value matches).

## 9. Reserved for future use — not used in the 100-pair dataset

```
OPEN <reason_code>
```

A placeholder statement for COBOL constructs the current grammar cannot
represent (e.g. future VAULT-CBS syntax). It parses and canonicalizes,
but `cmir_to_java.py` refuses to emit Java for any program containing it
(`JAVA_EMIT = FAIL, reason=CONTAINS_OPEN_NODE`) — an explicit, honest
failure rather than a guess. Not exercised by any of the 100 Step B2
pairs; kept reserved per instructions §51.

## 10. Worked example

COBOL:
```cobol
       IDENTIFICATION DIVISION.
       PROGRAM-ID. SAMPLE.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-A PIC 9(3) VALUE 10.
       01 WS-B PIC 9(3) VALUE 20.
       PROCEDURE DIVISION.
           ADD WS-A TO WS-B.
           DISPLAY WS-B.
           STOP RUN.
```

CMIR:
```
CMIR_VERSION 0.1
PROGRAM SAMPLE

VAR WS-A DECIMAL 3 0 UNSIGNED INIT_INT 10
VAR WS-B DECIMAL 3 0 UNSIGNED INIT_INT 20

ADD VAR WS-A TO VAR WS-B
DISPLAY VAR WS-B
STOP

END_PROGRAM
```

## 11. Idempotence invariant

For every valid CMIR text `x`:

```
canonicalize(parse(x)) == canonicalize(parse(canonicalize(parse(x))))
```

Verified for all 100 Step B2 reference pairs in
`10_reports/bootstrap_step_b3_infrastructure_validation.json` before any
model training was attempted (instructions §18/§26).
