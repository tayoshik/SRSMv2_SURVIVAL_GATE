"""
Bootstrap Step B2 dataset generator: 100 COBOL->Java pairs.

REFERENCE_TARGET_AUTHOR = CLAUDE_CODE for every Java side (this generator).
Nothing here is SRSM output. Expected values are computed once in Python
and embedded in both the COBOL and the Java side identically, but every
pair still goes through REAL oracle verification (GnuCOBOL compile+execute,
javac/java compile+execute, byte-exact stdout+exit-code comparison) in
build_step_b2_dataset.py before being accepted - this generator does not
itself decide correctness, it only proposes candidates.

Layers:
  A (30) - reused verbatim from the Step B 40-pair dataset's atomic
            single/dual-construct train pairs (b001-b030), re-IDed.
  B (50) - compositions of 3+ constructs. 4 reused from Step B's
            validation set (2-construct combos), 46 newly generated via
            parameterized template families (3-4 variants each).
  C (20) - long-dependency: a declared variable's PROCEDURE DIVISION use
            is separated from its WORKING-STORAGE declaration by filler
            fields/paragraphs targeting ~32/64/128/256 character gaps
            (this tokenizer is char-level, so char count ~= token count).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from step_b_dataset_pairs import PAIRS as STEP_B_PAIRS  # noqa: E402

PAIRS = []


def add(id_, family, layer, cobol, java, long_dep_chars=0):
    PAIRS.append({"id": id_, "family": family, "layer": layer, "cobol": cobol, "java": java,
                  "long_dependency_chars": long_dep_chars})


# ============================================================
# LAYER A (30) - reused verbatim from Step B, re-IDed c001-c030
# ============================================================
_reuse_ids = ["b001", "b002", "b003", "b004", "b005", "b006", "b007", "b008", "b009", "b010",
              "b011", "b012", "b013", "b014", "b015", "b016", "b017", "b018", "b019", "b020",
              "b021", "b022", "b023", "b024", "b025", "b026", "b027", "b028", "b029", "b030"]
_by_id = {p["id"]: p for p in STEP_B_PAIRS}
for i, old_id in enumerate(_reuse_ids, start=1):
    src = _by_id[old_id]
    add(f"c{i:03d}", src["family"], "A", src["cobol"], src["java"])

# ============================================================
# LAYER B (50): 4 reused (2-construct, from Step B validation)
# + 46 newly generated compositions (3+ constructs)
# ============================================================
_reuse_val_ids = ["b033", "b034", "b035", "b036"]
_next = 31
for old_id in _reuse_val_ids:
    src = _by_id[old_id]
    add(f"c{_next:03d}", src["family"], "B", src["cobol"], src["java"])
    _next += 1


def prog_header(pid):
    return pid.upper()


def compose_move_if_add(idx, base, bonus, threshold):
    pid = f"MVIFADD{idx}"
    result = base + bonus if base > threshold else base
    cobol = f"""       IDENTIFICATION DIVISION.
       PROGRAM-ID. {pid}.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-BASE PIC 9(5).
       01 WS-BONUS PIC 9(4) VALUE {bonus}.
       01 WS-RESULT PIC 9(5).
       PROCEDURE DIVISION.
           MOVE {base} TO WS-BASE.
           IF WS-BASE > {threshold}
               ADD WS-BONUS TO WS-BASE
           END-IF.
           MOVE WS-BASE TO WS-RESULT.
           DISPLAY WS-RESULT.
           STOP RUN.
"""
    java = f"""public class {pid.title()} {{
    public static void main(String[] args) {{
        int wsBase = {base};
        int wsBonus = {bonus};
        if (wsBase > {threshold}) {{
            wsBase = wsBase + wsBonus;
        }}
        int wsResult = wsBase;
        System.out.println(String.format("%05d", wsResult));
    }}
}}
"""
    return pid, "MOVE+IF+ADD", cobol, java


def compose_evaluate_perform_times(idx, tier, base, times):
    pid = f"EVPERF{idx}"
    per_iter = base if tier == 1 else (base * 2 if tier == 2 else base * 3)
    total = per_iter * times
    cobol = f"""       IDENTIFICATION DIVISION.
       PROGRAM-ID. {pid}.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-TIER PIC 9(1) VALUE {tier}.
       01 WS-PER-ITER PIC 9(5).
       01 WS-TOTAL PIC 9(6) VALUE 0.
       PROCEDURE DIVISION.
           EVALUATE WS-TIER
               WHEN 1
                   MOVE {base} TO WS-PER-ITER
               WHEN 2
                   MOVE {base * 2} TO WS-PER-ITER
               WHEN OTHER
                   MOVE {base * 3} TO WS-PER-ITER
           END-EVALUATE.
           PERFORM {times} TIMES
               ADD WS-PER-ITER TO WS-TOTAL
           END-PERFORM.
           DISPLAY WS-TOTAL.
           STOP RUN.
"""
    java = f"""public class {pid.title()} {{
    public static void main(String[] args) {{
        int wsTier = {tier};
        int wsPerIter;
        switch (wsTier) {{
            case 1: wsPerIter = {base}; break;
            case 2: wsPerIter = {base * 2}; break;
            default: wsPerIter = {base * 3};
        }}
        int wsTotal = 0;
        for (int i = 0; i < {times}; i++) {{
            wsTotal = wsTotal + wsPerIter;
        }}
        System.out.println(String.format("%06d", wsTotal));
    }}
}}
"""
    return pid, "EVALUATE+PERFORM_TIMES+ADD", cobol, java


def compose_level88_if_move(idx, status, bal):
    pid = f"L88IFM{idx}"
    is_active = status == "A"
    msg = "ACTIVE HIGH" if (is_active and bal > 1000) else ("ACTIVE LOW" if is_active else "INACTIVE")
    cobol = f"""       IDENTIFICATION DIVISION.
       PROGRAM-ID. {pid}.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-STATUS PIC X(1) VALUE "{status}".
           88 WS-ACTIVE VALUE "A".
       01 WS-BAL PIC S9(6) VALUE {bal}.
       01 WS-MSG PIC X(15).
       PROCEDURE DIVISION.
           IF WS-ACTIVE
               IF WS-BAL > 1000
                   MOVE "ACTIVE HIGH    " TO WS-MSG
               ELSE
                   MOVE "ACTIVE LOW     " TO WS-MSG
               END-IF
           ELSE
               MOVE "INACTIVE       " TO WS-MSG
           END-IF.
           DISPLAY WS-MSG.
           STOP RUN.
"""
    java = f"""public class {pid.title()} {{
    public static void main(String[] args) {{
        String wsStatus = "{status}";
        boolean wsActive = wsStatus.equals("A");
        int wsBal = {bal};
        String wsMsg;
        if (wsActive) {{
            if (wsBal > 1000) {{
                wsMsg = "ACTIVE HIGH    ";
            }} else {{
                wsMsg = "ACTIVE LOW     ";
            }}
        }} else {{
            wsMsg = "INACTIVE       ";
        }}
        System.out.println(wsMsg);
    }}
}}
"""
    return pid, "LEVEL88+NESTED_IF+MOVE", cobol, java


def compose_perform_varying_if_add(idx, n, threshold):
    pid = f"PVIFADD{idx}"
    total = sum(i for i in range(1, n + 1) if i > threshold)
    cobol = f"""       IDENTIFICATION DIVISION.
       PROGRAM-ID. {pid}.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-I PIC 9(3) VALUE 0.
       01 WS-TOTAL PIC 9(5) VALUE 0.
       PROCEDURE DIVISION.
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > {n}
               IF WS-I > {threshold}
                   ADD WS-I TO WS-TOTAL
               END-IF
           END-PERFORM.
           DISPLAY WS-TOTAL.
           STOP RUN.
"""
    java = f"""public class {pid.title()} {{
    public static void main(String[] args) {{
        int wsTotal = 0;
        for (int wsI = 1; wsI <= {n}; wsI = wsI + 1) {{
            if (wsI > {threshold}) {{
                wsTotal = wsTotal + wsI;
            }}
        }}
        System.out.println(String.format("%05d", wsTotal));
    }}
}}
"""
    return pid, "PERFORM_VARYING+IF+ADD", cobol, java


def compose_occurs_perform_add(idx, values):
    pid = f"OCCPERF{idx}"
    n = len(values)
    total = sum(values)
    moves = "\n".join(f"           MOVE {v} TO WS-NUM({j+1})." for j, v in enumerate(values))
    java_inits = "\n".join(f"        wsNum[{j}] = {v};" for j, v in enumerate(values))
    cobol = f"""       IDENTIFICATION DIVISION.
       PROGRAM-ID. {pid}.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-NUMS.
           05 WS-NUM PIC 9(4) OCCURS {n} TIMES.
       01 WS-I PIC 9(2) VALUE 0.
       01 WS-SUM PIC 9(6) VALUE 0.
       PROCEDURE DIVISION.
{moves}
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > {n}
               ADD WS-NUM(WS-I) TO WS-SUM
           END-PERFORM.
           DISPLAY WS-SUM.
           STOP RUN.
"""
    java = f"""public class {pid.title()} {{
    public static void main(String[] args) {{
        int[] wsNum = new int[{n}];
{java_inits}
        int wsSum = 0;
        for (int i = 0; i < {n}; i++) {{
            wsSum = wsSum + wsNum[i];
        }}
        System.out.println(String.format("%06d", wsSum));
    }}
}}
"""
    return pid, "OCCURS+PERFORM_VARYING+ADD", cobol, java


def compose_nested_if_compute(idx, a, b, c):
    pid = f"NIFCOMP{idx}"
    if a > b:
        result = (a - b) * c
    else:
        result = (b - a) + c
    cobol = f"""       IDENTIFICATION DIVISION.
       PROGRAM-ID. {pid}.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-A PIC 9(4) VALUE {a}.
       01 WS-B PIC 9(4) VALUE {b}.
       01 WS-C PIC 9(4) VALUE {c}.
       01 WS-RESULT PIC 9(6).
       PROCEDURE DIVISION.
           IF WS-A > WS-B
               COMPUTE WS-RESULT = (WS-A - WS-B) * WS-C
           ELSE
               COMPUTE WS-RESULT = (WS-B - WS-A) + WS-C
           END-IF.
           DISPLAY WS-RESULT.
           STOP RUN.
"""
    java = f"""public class {pid.title()} {{
    public static void main(String[] args) {{
        int wsA = {a};
        int wsB = {b};
        int wsC = {c};
        int wsResult;
        if (wsA > wsB) {{
            wsResult = (wsA - wsB) * wsC;
        }} else {{
            wsResult = (wsB - wsA) + wsC;
        }}
        System.out.println(String.format("%06d", wsResult));
    }}
}}
"""
    return pid, "NESTED_IF+COMPUTE", cobol, java


def compose_evaluate_subtract_divide(idx, kind, amount, fee, divisor):
    pid = f"EVSUBDIV{idx}"
    if kind == "S":
        net = amount - fee
        result = net // divisor
    else:
        result = 0
    cobol = f"""       IDENTIFICATION DIVISION.
       PROGRAM-ID. {pid}.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-KIND PIC X(1) VALUE "{kind}".
       01 WS-AMOUNT PIC 9(6) VALUE {amount}.
       01 WS-FEE PIC 9(5) VALUE {fee}.
       01 WS-DIVISOR PIC 9(3) VALUE {divisor}.
       01 WS-NET PIC 9(6).
       01 WS-RESULT PIC 9(6).
       PROCEDURE DIVISION.
           EVALUATE WS-KIND
               WHEN "S"
                   SUBTRACT WS-FEE FROM WS-AMOUNT GIVING WS-NET
                   DIVIDE WS-NET BY WS-DIVISOR GIVING WS-RESULT
               WHEN OTHER
                   MOVE 0 TO WS-RESULT
           END-EVALUATE.
           DISPLAY WS-RESULT.
           STOP RUN.
"""
    java = f"""public class {pid.title()} {{
    public static void main(String[] args) {{
        String wsKind = "{kind}";
        int wsAmount = {amount};
        int wsFee = {fee};
        int wsDivisor = {divisor};
        int wsResult;
        switch (wsKind) {{
            case "S":
                int wsNet = wsAmount - wsFee;
                wsResult = wsNet / wsDivisor;
                break;
            default:
                wsResult = 0;
        }}
        System.out.println(String.format("%06d", wsResult));
    }}
}}
"""
    return pid, "EVALUATE+SUBTRACT+DIVIDE", cobol, java


def compose_move_evaluate_compute(idx, code, x, y):
    pid = f"MVEVCOMP{idx}"
    if code == 1:
        result = x + y
    elif code == 2:
        result = x * y
    else:
        result = x - y if x > y else y - x
    cobol = f"""       IDENTIFICATION DIVISION.
       PROGRAM-ID. {pid}.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-CODE PIC 9(1).
       01 WS-X PIC 9(4) VALUE {x}.
       01 WS-Y PIC 9(4) VALUE {y}.
       01 WS-RESULT PIC 9(6).
       PROCEDURE DIVISION.
           MOVE {code} TO WS-CODE.
           EVALUATE WS-CODE
               WHEN 1
                   COMPUTE WS-RESULT = WS-X + WS-Y
               WHEN 2
                   COMPUTE WS-RESULT = WS-X * WS-Y
               WHEN OTHER
                   IF WS-X > WS-Y
                       COMPUTE WS-RESULT = WS-X - WS-Y
                   ELSE
                       COMPUTE WS-RESULT = WS-Y - WS-X
                   END-IF
           END-EVALUATE.
           DISPLAY WS-RESULT.
           STOP RUN.
"""
    java = f"""public class {pid.title()} {{
    public static void main(String[] args) {{
        int wsCode = {code};
        int wsX = {x};
        int wsY = {y};
        int wsResult;
        switch (wsCode) {{
            case 1:
                wsResult = wsX + wsY;
                break;
            case 2:
                wsResult = wsX * wsY;
                break;
            default:
                if (wsX > wsY) {{
                    wsResult = wsX - wsY;
                }} else {{
                    wsResult = wsY - wsX;
                }}
        }}
        System.out.println(String.format("%06d", wsResult));
    }}
}}
"""
    return pid, "MOVE+EVALUATE+COMPUTE+NESTED_IF", cobol, java


def compose_if_perform_times_multiply(idx, qty, unit, times):
    pid = f"IFPERFMUL{idx}"
    multiplier = 2 if qty > 10 else 1
    total = unit * multiplier
    for _ in range(times):
        total = total  # unchanged per iter placeholder; real compute below
    final_total = (unit * multiplier) * times
    cobol = f"""       IDENTIFICATION DIVISION.
       PROGRAM-ID. {pid}.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-QTY PIC 9(3) VALUE {qty}.
       01 WS-UNIT PIC 9(4) VALUE {unit}.
       01 WS-MULT PIC 9(1).
       01 WS-TOTAL PIC 9(7) VALUE 0.
       PROCEDURE DIVISION.
           IF WS-QTY > 10
               MOVE 2 TO WS-MULT
           ELSE
               MOVE 1 TO WS-MULT
           END-IF.
           PERFORM {times} TIMES
               COMPUTE WS-TOTAL = WS-TOTAL + (WS-UNIT * WS-MULT)
           END-PERFORM.
           DISPLAY WS-TOTAL.
           STOP RUN.
"""
    java = f"""public class {pid.title()} {{
    public static void main(String[] args) {{
        int wsQty = {qty};
        int wsUnit = {unit};
        int wsMult;
        if (wsQty > 10) {{
            wsMult = 2;
        }} else {{
            wsMult = 1;
        }}
        int wsTotal = 0;
        for (int i = 0; i < {times}; i++) {{
            wsTotal = wsTotal + (wsUnit * wsMult);
        }}
        System.out.println(String.format("%07d", wsTotal));
    }}
}}
"""
    return pid, "IF+PERFORM_TIMES+COMPUTE", cobol, java


def compose_occurs_if_search(idx, values, target):
    pid = f"OCCIFSCH{idx}"
    n = len(values)
    found = "Y" if target in values else "N"
    moves = "\n".join(f"           MOVE {v} TO WS-NUM({j+1})." for j, v in enumerate(values))
    java_inits = "\n".join(f"        wsNum[{j}] = {v};" for j, v in enumerate(values))
    cobol = f"""       IDENTIFICATION DIVISION.
       PROGRAM-ID. {pid}.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-NUMS.
           05 WS-NUM PIC 9(4) OCCURS {n} TIMES.
       01 WS-TARGET PIC 9(4) VALUE {target}.
       01 WS-I PIC 9(2) VALUE 0.
       01 WS-FOUND PIC X(1) VALUE "N".
       PROCEDURE DIVISION.
{moves}
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > {n}
               IF WS-NUM(WS-I) = WS-TARGET
                   MOVE "Y" TO WS-FOUND
               END-IF
           END-PERFORM.
           DISPLAY WS-FOUND.
           STOP RUN.
"""
    java = f"""public class {pid.title()} {{
    public static void main(String[] args) {{
        int[] wsNum = new int[{n}];
{java_inits}
        int wsTarget = {target};
        String wsFound = "N";
        for (int i = 0; i < {n}; i++) {{
            if (wsNum[i] == wsTarget) {{
                wsFound = "Y";
            }}
        }}
        System.out.println(wsFound);
    }}
}}
"""
    return pid, "OCCURS+PERFORM_VARYING+IF", cobol, java


def compose_level88_evaluate(idx, status):
    pid = f"L88EVAL{idx}"
    if status == "A":
        msg = "PROCESS ACTIVE"
    elif status == "F":
        msg = "PROCESS FROZEN"
    elif status == "C":
        msg = "PROCESS CLOSED"
    else:
        msg = "PROCESS UNKNOWN"
    cobol = f"""       IDENTIFICATION DIVISION.
       PROGRAM-ID. {pid}.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-STATUS PIC X(1) VALUE "{status}".
           88 WS-ACTIVE VALUE "A".
           88 WS-FROZEN VALUE "F".
           88 WS-CLOSED VALUE "C".
       PROCEDURE DIVISION.
           EVALUATE TRUE
               WHEN WS-ACTIVE
                   DISPLAY "PROCESS ACTIVE"
               WHEN WS-FROZEN
                   DISPLAY "PROCESS FROZEN"
               WHEN WS-CLOSED
                   DISPLAY "PROCESS CLOSED"
               WHEN OTHER
                   DISPLAY "PROCESS UNKNOWN"
           END-EVALUATE.
           STOP RUN.
"""
    java = f"""public class {pid.title()} {{
    public static void main(String[] args) {{
        String wsStatus = "{status}";
        boolean wsActive = wsStatus.equals("A");
        boolean wsFrozen = wsStatus.equals("F");
        boolean wsClosed = wsStatus.equals("C");
        if (wsActive) {{
            System.out.println("PROCESS ACTIVE");
        }} else if (wsFrozen) {{
            System.out.println("PROCESS FROZEN");
        }} else if (wsClosed) {{
            System.out.println("PROCESS CLOSED");
        }} else {{
            System.out.println("PROCESS UNKNOWN");
        }}
    }}
}}
"""
    return pid, "LEVEL88+EVALUATE", cobol, java


# Generate Layer B variants
_layer_b_generators = [
    (compose_move_if_add, [(1, 500, 100, 300), (2, 800, 50, 900), (3, 200, 400, 100), (4, 999, 1, 500), (5, 300, 200, 250)]),
    (compose_evaluate_perform_times, [(1, 1, 50, 4), (2, 2, 30, 5), (3, 3, 20, 3), (4, 1, 15, 6)]),
    (compose_level88_if_move, [(1, "A", 1500), (2, "A", 500), (3, "C", 100), (4, "A", 1001), (5, "A", 999)]),
    (compose_perform_varying_if_add, [(1, 10, 5), (2, 20, 15), (3, 8, 3), (4, 12, 6)]),
    (compose_occurs_perform_add, [(1, [10, 20, 30]), (2, [5, 15, 25, 35]), (3, [100, 200]), (4, [1, 2, 3, 4, 5])]),
    (compose_nested_if_compute, [(1, 50, 20, 3), (2, 10, 40, 2), (3, 100, 100, 5), (4, 75, 25, 4)]),
    (compose_evaluate_subtract_divide, [(1, "S", 500, 50, 5), (2, "S", 1000, 100, 10), (3, "X", 200, 20, 2), (4, "S", 300, 30, 3)]),
    (compose_move_evaluate_compute, [(1, 1, 10, 20), (2, 2, 6, 7), (3, 3, 50, 30), (4, 3, 10, 40)]),
    (compose_if_perform_times_multiply, [(1, 15, 100, 3), (2, 5, 50, 4), (3, 20, 10, 5), (4, 11, 20, 2)]),
    (compose_occurs_if_search, [(1, [10, 20, 30], 20), (2, [1, 2, 3], 5), (3, [7, 14, 21], 21), (4, [8, 16, 24], 99)]),
    (compose_level88_evaluate, [(1, "A"), (2, "F"), (3, "C"), (4, "X")]),
]

for gen_fn, variants in _layer_b_generators:
    for variant_args in variants:
        pid, family, cobol, java = gen_fn(*variant_args)
        add(f"c{_next:03d}", family, "B", cobol, java)
        _next += 1
        if _next > 80:  # cap layer B at 50 total (c031..c080)
            break
    if _next > 80:
        break

# ============================================================
# LAYER C (20): long-dependency - filler between declaration and use
# ============================================================

def make_filler_fields(n_fields, start_idx=900):
    """Unused 01-level WORKING-STORAGE filler fields, ~13 chars each line."""
    lines = []
    for i in range(n_fields):
        lines.append(f"       01 WS-FILLER-{start_idx + i} PIC X(4) VALUE \"XXXX\".")
    return "\n".join(lines)


def make_filler_paragraph_lines(n_lines):
    lines = []
    for i in range(n_lines):
        lines.append(f"           DISPLAY \"FILLER-LINE-{i:03d}\" NO ADVANCING.")
    return "\n".join(lines)


def compose_long_dependency(idx, gap_chars, a, b):
    """Declares WS-A, pads WORKING-STORAGE and PROCEDURE DIVISION with
    filler until the gap between declaration and use is approximately
    gap_chars characters, then adds WS-A to WS-B and displays the result.
    Filler DISPLAY lines write to stdout with NO ADVANCING then are
    overwritten conceptually - to keep the oracle simple, filler
    paragraphs write to a throwaway field instead of DISPLAY, so stdout
    stays exactly one line for easy behavioral comparison."""
    pid = f"LONGDEP{idx}"
    result = a + b
    n_ws_filler = max(1, gap_chars // 40)
    n_proc_filler = max(1, gap_chars // 45)
    ws_filler = "\n".join(f"       01 WS-FILLER-{idx}-{i} PIC X(4) VALUE \"XXXX\"." for i in range(n_ws_filler))
    proc_filler = "\n".join(f"           MOVE WS-FILLER-{idx}-{i % n_ws_filler} TO WS-SINK."
                              for i in range(n_proc_filler))
    actual_gap = len(ws_filler) + len(proc_filler)
    cobol = f"""       IDENTIFICATION DIVISION.
       PROGRAM-ID. {pid}.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-A PIC 9(5) VALUE {a}.
{ws_filler}
       01 WS-SINK PIC X(4).
       01 WS-B PIC 9(5) VALUE {b}.
       01 WS-RESULT PIC 9(6).
       PROCEDURE DIVISION.
{proc_filler}
           ADD WS-A TO WS-B GIVING WS-RESULT.
           DISPLAY WS-RESULT.
           STOP RUN.
"""
    java = f"""public class {pid.title()} {{
    public static void main(String[] args) {{
        int wsA = {a};
        int wsB = {b};
        int wsResult = wsA + wsB;
        System.out.println(String.format("%06d", wsResult));
    }}
}}
"""
    return pid, "LONG_DEPENDENCY_ADD", cobol, java, actual_gap


_long_dep_targets = [32, 64, 128, 256]
_long_dep_values = [(100, 200), (50, 75), (999, 1), (12345, 54321), (7, 8)]
_c_idx = 1
for gap in _long_dep_targets:
    for a, b in _long_dep_values:
        if _c_idx > 20:
            break
        pid, family, cobol, java, actual_gap = compose_long_dependency(_c_idx, gap, a, b)
        add(f"c{_next:03d}", f"{family}_target{gap}", "C", cobol, java, long_dep_chars=actual_gap)
        _next += 1
        _c_idx += 1

print(f"Total pairs generated: {len(PAIRS)}", file=sys.stderr)
layer_counts = {}
for p in PAIRS:
    layer_counts[p["layer"]] = layer_counts.get(p["layer"], 0) + 1
print(f"Layer counts: {layer_counts}", file=sys.stderr)
