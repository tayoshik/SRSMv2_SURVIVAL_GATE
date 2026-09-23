"""
Bootstrap Step B dataset: 40 COBOL->Java pairs.

REFERENCE_TARGET_AUTHOR = CLAUDE_CODE for every .java string below.
Nothing here is SRSM output. Every pair must pass the oracle verification
pipeline (build_step_b_dataset.py) - COBOL compile, COBOL execute, Java
compile, Java execute, stdout+exit-code equality - before being accepted
into the dataset. Java is what gets adjusted to match the COBOL oracle if
they disagree; COBOL here is Claude-authored synthetic training data (not
VAULT-CBS source), so both sides may be corrected during construction, but
only a pair that passes real compilation/execution on both sides ships.

Each entry: id, family (single primary construct, or '+' joined list for
compositional items), split ('train'/'validation'/'test'), cobol, java.
Java class name always matches the COBOL PROGRAM-ID (PascalCase).
"""

PAIRS = []


def add(id_, family, split, cobol, java):
    PAIRS.append({"id": id_, "family": family, "split": split, "cobol": cobol, "java": java})


# ============================================================
# TRAIN (32) - one primary construct at a time, few variants each
# ============================================================

# --- MOVE + DISPLAY (3) ---
add("b001", "MOVE", "train",
"""       IDENTIFICATION DIVISION.
       PROGRAM-ID. MOVENUM1.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-NUM PIC 9(4).
       PROCEDURE DIVISION.
           MOVE 42 TO WS-NUM.
           DISPLAY WS-NUM.
           STOP RUN.
""",
"""public class Movenum1 {
    public static void main(String[] args) {
        int wsNum = 42;
        System.out.println(String.format("%04d", wsNum));
    }
}
""")

add("b002", "MOVE", "train",
"""       IDENTIFICATION DIVISION.
       PROGRAM-ID. MOVESTR1.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-NAME PIC X(10).
       PROCEDURE DIVISION.
           MOVE "BANK" TO WS-NAME.
           DISPLAY WS-NAME.
           STOP RUN.
""",
"""public class Movestr1 {
    public static void main(String[] args) {
        String wsName = String.format("%-10s", "BANK");
        System.out.println(wsName);
    }
}
""")

add("b003", "MOVE", "train",
"""       IDENTIFICATION DIVISION.
       PROGRAM-ID. MOVEMULT1.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-A PIC 9(3).
       01 WS-B PIC 9(3).
       PROCEDURE DIVISION.
           MOVE 7 TO WS-A.
           MOVE WS-A TO WS-B.
           DISPLAY WS-A.
           DISPLAY WS-B.
           STOP RUN.
""",
"""public class Movemult1 {
    public static void main(String[] args) {
        int wsA = 7;
        int wsB = wsA;
        System.out.println(String.format("%03d", wsA));
        System.out.println(String.format("%03d", wsB));
    }
}
""")

# --- ADD + DISPLAY (3) ---
add("b004", "ADD", "train",
"""       IDENTIFICATION DIVISION.
       PROGRAM-ID. ADDNUM1.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-A PIC 9(4) VALUE 100.
       01 WS-B PIC 9(4) VALUE 50.
       PROCEDURE DIVISION.
           ADD WS-A TO WS-B.
           DISPLAY WS-B.
           STOP RUN.
""",
"""public class Addnum1 {
    public static void main(String[] args) {
        int wsA = 100;
        int wsB = 50;
        wsB = wsB + wsA;
        System.out.println(String.format("%04d", wsB));
    }
}
""")

add("b005", "ADD", "train",
"""       IDENTIFICATION DIVISION.
       PROGRAM-ID. ADDNUM2.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-A PIC 9(4) VALUE 12.
       01 WS-B PIC 9(4) VALUE 34.
       01 WS-C PIC 9(4).
       PROCEDURE DIVISION.
           ADD WS-A WS-B GIVING WS-C.
           DISPLAY WS-C.
           STOP RUN.
""",
"""public class Addnum2 {
    public static void main(String[] args) {
        int wsA = 12;
        int wsB = 34;
        int wsC = wsA + wsB;
        System.out.println(String.format("%04d", wsC));
    }
}
""")

add("b006", "ADD", "train",
"""       IDENTIFICATION DIVISION.
       PROGRAM-ID. ADDNUM3.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-A PIC 9(3) VALUE 5.
       01 WS-B PIC 9(3) VALUE 10.
       01 WS-C PIC 9(3) VALUE 15.
       01 WS-D PIC 9(4).
       PROCEDURE DIVISION.
           ADD WS-A WS-B WS-C GIVING WS-D.
           DISPLAY WS-D.
           STOP RUN.
""",
"""public class Addnum3 {
    public static void main(String[] args) {
        int wsA = 5;
        int wsB = 10;
        int wsC = 15;
        int wsD = wsA + wsB + wsC;
        System.out.println(String.format("%04d", wsD));
    }
}
""")

# --- SUBTRACT + DISPLAY (3) ---
add("b007", "SUBTRACT", "train",
"""       IDENTIFICATION DIVISION.
       PROGRAM-ID. SUBNUM1.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-A PIC 9(4) VALUE 30.
       01 WS-B PIC 9(4) VALUE 100.
       PROCEDURE DIVISION.
           SUBTRACT WS-A FROM WS-B.
           DISPLAY WS-B.
           STOP RUN.
""",
"""public class Subnum1 {
    public static void main(String[] args) {
        int wsA = 30;
        int wsB = 100;
        wsB = wsB - wsA;
        System.out.println(String.format("%04d", wsB));
    }
}
""")

add("b008", "SUBTRACT", "train",
"""       IDENTIFICATION DIVISION.
       PROGRAM-ID. SUBNUM2.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-A PIC 9(4) VALUE 80.
       01 WS-B PIC 9(4) VALUE 20.
       01 WS-C PIC 9(4).
       PROCEDURE DIVISION.
           SUBTRACT WS-B FROM WS-A GIVING WS-C.
           DISPLAY WS-C.
           STOP RUN.
""",
"""public class Subnum2 {
    public static void main(String[] args) {
        int wsA = 80;
        int wsB = 20;
        int wsC = wsA - wsB;
        System.out.println(String.format("%04d", wsC));
    }
}
""")

add("b009", "SUBTRACT", "train",
"""       IDENTIFICATION DIVISION.
       PROGRAM-ID. SUBNUM3.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-A PIC S9(4) VALUE 10.
       01 WS-B PIC S9(4) VALUE 25.
       01 WS-C PIC S9(4).
       PROCEDURE DIVISION.
           SUBTRACT WS-B FROM WS-A GIVING WS-C.
           DISPLAY WS-C.
           STOP RUN.
""",
"""public class Subnum3 {
    public static void main(String[] args) {
        int wsA = 10;
        int wsB = 25;
        int wsC = wsA - wsB;
        String sign = wsC < 0 ? "-" : "+";
        System.out.println(sign + String.format("%04d", Math.abs(wsC)));
    }
}
""")

# --- MULTIPLY + DISPLAY (3) ---
add("b010", "MULTIPLY", "train",
"""       IDENTIFICATION DIVISION.
       PROGRAM-ID. MULNUM1.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-A PIC 9(4) VALUE 6.
       01 WS-B PIC 9(4) VALUE 7.
       PROCEDURE DIVISION.
           MULTIPLY WS-A BY WS-B.
           DISPLAY WS-B.
           STOP RUN.
""",
"""public class Mulnum1 {
    public static void main(String[] args) {
        int wsA = 6;
        int wsB = 7;
        wsB = wsB * wsA;
        System.out.println(String.format("%04d", wsB));
    }
}
""")

add("b011", "MULTIPLY", "train",
"""       IDENTIFICATION DIVISION.
       PROGRAM-ID. MULNUM2.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-A PIC 9(3) VALUE 9.
       01 WS-B PIC 9(3) VALUE 9.
       01 WS-C PIC 9(4).
       PROCEDURE DIVISION.
           MULTIPLY WS-A BY WS-B GIVING WS-C.
           DISPLAY WS-C.
           STOP RUN.
""",
"""public class Mulnum2 {
    public static void main(String[] args) {
        int wsA = 9;
        int wsB = 9;
        int wsC = wsA * wsB;
        System.out.println(String.format("%04d", wsC));
    }
}
""")

add("b012", "MULTIPLY", "train",
"""       IDENTIFICATION DIVISION.
       PROGRAM-ID. MULNUM3.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-RATE PIC 9(2) VALUE 5.
       01 WS-QTY PIC 9(3) VALUE 20.
       01 WS-TOTAL PIC 9(5).
       PROCEDURE DIVISION.
           MULTIPLY WS-RATE BY WS-QTY GIVING WS-TOTAL.
           DISPLAY WS-TOTAL.
           STOP RUN.
""",
"""public class Mulnum3 {
    public static void main(String[] args) {
        int wsRate = 5;
        int wsQty = 20;
        int wsTotal = wsRate * wsQty;
        System.out.println(String.format("%05d", wsTotal));
    }
}
""")

# --- DIVIDE + DISPLAY (3) ---
add("b013", "DIVIDE", "train",
"""       IDENTIFICATION DIVISION.
       PROGRAM-ID. DIVNUM1.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-A PIC 9(4) VALUE 100.
       01 WS-B PIC 9(4) VALUE 4.
       PROCEDURE DIVISION.
           DIVIDE WS-B INTO WS-A.
           DISPLAY WS-A.
           STOP RUN.
""",
"""public class Divnum1 {
    public static void main(String[] args) {
        int wsA = 100;
        int wsB = 4;
        wsA = wsA / wsB;
        System.out.println(String.format("%04d", wsA));
    }
}
""")

add("b014", "DIVIDE", "train",
"""       IDENTIFICATION DIVISION.
       PROGRAM-ID. DIVNUM2.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-A PIC 9(4) VALUE 17.
       01 WS-B PIC 9(4) VALUE 5.
       01 WS-C PIC 9(4).
       PROCEDURE DIVISION.
           DIVIDE WS-A BY WS-B GIVING WS-C.
           DISPLAY WS-C.
           STOP RUN.
""",
"""public class Divnum2 {
    public static void main(String[] args) {
        int wsA = 17;
        int wsB = 5;
        int wsC = wsA / wsB;
        System.out.println(String.format("%04d", wsC));
    }
}
""")

add("b015", "DIVIDE", "train",
"""       IDENTIFICATION DIVISION.
       PROGRAM-ID. DIVNUM3.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-A PIC 9(4) VALUE 17.
       01 WS-B PIC 9(4) VALUE 5.
       01 WS-Q PIC 9(4).
       01 WS-R PIC 9(4).
       PROCEDURE DIVISION.
           DIVIDE WS-A BY WS-B GIVING WS-Q REMAINDER WS-R.
           DISPLAY WS-Q.
           DISPLAY WS-R.
           STOP RUN.
""",
"""public class Divnum3 {
    public static void main(String[] args) {
        int wsA = 17;
        int wsB = 5;
        int wsQ = wsA / wsB;
        int wsR = wsA % wsB;
        System.out.println(String.format("%04d", wsQ));
        System.out.println(String.format("%04d", wsR));
    }
}
""")

# --- COMPUTE + DISPLAY (3) ---
add("b016", "COMPUTE", "train",
"""       IDENTIFICATION DIVISION.
       PROGRAM-ID. COMPUTE1.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-A PIC 9(4) VALUE 10.
       01 WS-B PIC 9(4) VALUE 20.
       01 WS-C PIC 9(4) VALUE 3.
       01 WS-RESULT PIC 9(5).
       PROCEDURE DIVISION.
           COMPUTE WS-RESULT = (WS-A + WS-B) * WS-C.
           DISPLAY WS-RESULT.
           STOP RUN.
""",
"""public class Compute1 {
    public static void main(String[] args) {
        int wsA = 10;
        int wsB = 20;
        int wsC = 3;
        int wsResult = (wsA + wsB) * wsC;
        System.out.println(String.format("%05d", wsResult));
    }
}
""")

add("b017", "COMPUTE", "train",
"""       IDENTIFICATION DIVISION.
       PROGRAM-ID. COMPUTE2.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-A PIC 9(4) VALUE 50.
       01 WS-B PIC 9(4) VALUE 4.
       01 WS-C PIC 9(4) VALUE 2.
       01 WS-RESULT PIC 9(5).
       PROCEDURE DIVISION.
           COMPUTE WS-RESULT = WS-A / WS-B + WS-C.
           DISPLAY WS-RESULT.
           STOP RUN.
""",
"""public class Compute2 {
    public static void main(String[] args) {
        int wsA = 50;
        int wsB = 4;
        int wsC = 2;
        int wsResult = wsA / wsB + wsC;
        System.out.println(String.format("%05d", wsResult));
    }
}
""")

add("b018", "COMPUTE", "train",
"""       IDENTIFICATION DIVISION.
       PROGRAM-ID. COMPUTE3.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-PRINCIPAL PIC 9(5) VALUE 1000.
       01 WS-RATE PIC 9(2) VALUE 5.
       01 WS-INTEREST PIC 9(5).
       PROCEDURE DIVISION.
           COMPUTE WS-INTEREST = WS-PRINCIPAL * WS-RATE / 100.
           DISPLAY WS-INTEREST.
           STOP RUN.
""",
"""public class Compute3 {
    public static void main(String[] args) {
        int wsPrincipal = 1000;
        int wsRate = 5;
        int wsInterest = wsPrincipal * wsRate / 100;
        System.out.println(String.format("%05d", wsInterest));
    }
}
""")

# --- IF/ELSE + DISPLAY (3) ---
add("b019", "IF", "train",
"""       IDENTIFICATION DIVISION.
       PROGRAM-ID. IFTEST1.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-AGE PIC 9(3) VALUE 25.
       PROCEDURE DIVISION.
           IF WS-AGE >= 18
               DISPLAY "ADULT"
           ELSE
               DISPLAY "MINOR"
           END-IF.
           STOP RUN.
""",
"""public class Iftest1 {
    public static void main(String[] args) {
        int wsAge = 25;
        if (wsAge >= 18) {
            System.out.println("ADULT");
        } else {
            System.out.println("MINOR");
        }
    }
}
""")

add("b020", "IF", "train",
"""       IDENTIFICATION DIVISION.
       PROGRAM-ID. IFTEST2.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-BAL PIC S9(6) VALUE -50.
       PROCEDURE DIVISION.
           IF WS-BAL < 0
               DISPLAY "OVERDRAWN"
           ELSE
               DISPLAY "OK"
           END-IF.
           STOP RUN.
""",
"""public class Iftest2 {
    public static void main(String[] args) {
        int wsBal = -50;
        if (wsBal < 0) {
            System.out.println("OVERDRAWN");
        } else {
            System.out.println("OK");
        }
    }
}
""")

add("b021", "IF", "train",
"""       IDENTIFICATION DIVISION.
       PROGRAM-ID. IFTEST3.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-SCORE PIC 9(3) VALUE 70.
       PROCEDURE DIVISION.
           IF WS-SCORE = 70
               DISPLAY "EXACT"
           END-IF.
           STOP RUN.
""",
"""public class Iftest3 {
    public static void main(String[] args) {
        int wsScore = 70;
        if (wsScore == 70) {
            System.out.println("EXACT");
        }
    }
}
""")

# --- Nested IF + DISPLAY (2) ---
add("b022", "NESTED_IF", "train",
"""       IDENTIFICATION DIVISION.
       PROGRAM-ID. NESTIF1.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-AGE PIC 9(3) VALUE 15.
       01 WS-HAS-PERMIT PIC X(1) VALUE "Y".
       PROCEDURE DIVISION.
           IF WS-AGE >= 18
               DISPLAY "ADULT"
           ELSE
               IF WS-HAS-PERMIT = "Y"
                   DISPLAY "MINOR WITH PERMIT"
               ELSE
                   DISPLAY "MINOR NO PERMIT"
               END-IF
           END-IF.
           STOP RUN.
""",
"""public class Nestif1 {
    public static void main(String[] args) {
        int wsAge = 15;
        String wsHasPermit = "Y";
        if (wsAge >= 18) {
            System.out.println("ADULT");
        } else {
            if (wsHasPermit.equals("Y")) {
                System.out.println("MINOR WITH PERMIT");
            } else {
                System.out.println("MINOR NO PERMIT");
            }
        }
    }
}
""")

add("b023", "NESTED_IF", "train",
"""       IDENTIFICATION DIVISION.
       PROGRAM-ID. NESTIF2.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-BAL PIC S9(6) VALUE 500.
       01 WS-STATUS PIC X(1) VALUE "A".
       PROCEDURE DIVISION.
           IF WS-STATUS = "A"
               IF WS-BAL > 0
                   DISPLAY "ACTIVE POSITIVE"
               ELSE
                   DISPLAY "ACTIVE NONPOSITIVE"
               END-IF
           ELSE
               DISPLAY "INACTIVE"
           END-IF.
           STOP RUN.
""",
"""public class Nestif2 {
    public static void main(String[] args) {
        int wsBal = 500;
        String wsStatus = "A";
        if (wsStatus.equals("A")) {
            if (wsBal > 0) {
                System.out.println("ACTIVE POSITIVE");
            } else {
                System.out.println("ACTIVE NONPOSITIVE");
            }
        } else {
            System.out.println("INACTIVE");
        }
    }
}
""")

# --- EVALUATE + DISPLAY (2) ---
add("b024", "EVALUATE", "train",
"""       IDENTIFICATION DIVISION.
       PROGRAM-ID. EVALTEST1.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-CODE PIC X(1) VALUE "B".
       PROCEDURE DIVISION.
           EVALUATE WS-CODE
               WHEN "A"
                   DISPLAY "ALPHA"
               WHEN "B"
                   DISPLAY "BETA"
               WHEN OTHER
                   DISPLAY "UNKNOWN"
           END-EVALUATE.
           STOP RUN.
""",
"""public class Evaltest1 {
    public static void main(String[] args) {
        String wsCode = "B";
        switch (wsCode) {
            case "A":
                System.out.println("ALPHA");
                break;
            case "B":
                System.out.println("BETA");
                break;
            default:
                System.out.println("UNKNOWN");
        }
    }
}
""")

add("b025", "EVALUATE", "train",
"""       IDENTIFICATION DIVISION.
       PROGRAM-ID. EVALTEST2.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-SCORE PIC 9(3) VALUE 85.
       PROCEDURE DIVISION.
           EVALUATE TRUE
               WHEN WS-SCORE >= 90
                   DISPLAY "A"
               WHEN WS-SCORE >= 80
                   DISPLAY "B"
               WHEN OTHER
                   DISPLAY "C"
           END-EVALUATE.
           STOP RUN.
""",
"""public class Evaltest2 {
    public static void main(String[] args) {
        int wsScore = 85;
        if (wsScore >= 90) {
            System.out.println("A");
        } else if (wsScore >= 80) {
            System.out.println("B");
        } else {
            System.out.println("C");
        }
    }
}
""")

# --- PERFORM TIMES + DISPLAY (2) ---
add("b026", "PERFORM_TIMES", "train",
"""       IDENTIFICATION DIVISION.
       PROGRAM-ID. PERFTIME1.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-SUM PIC 9(4) VALUE 0.
       01 WS-I PIC 9(2) VALUE 0.
       PROCEDURE DIVISION.
           PERFORM 5 TIMES
               ADD 1 TO WS-SUM
           END-PERFORM.
           DISPLAY WS-SUM.
           STOP RUN.
""",
"""public class Perftime1 {
    public static void main(String[] args) {
        int wsSum = 0;
        for (int i = 0; i < 5; i++) {
            wsSum = wsSum + 1;
        }
        System.out.println(String.format("%04d", wsSum));
    }
}
""")

add("b027", "PERFORM_TIMES", "train",
"""       IDENTIFICATION DIVISION.
       PROGRAM-ID. PERFTIME2.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-TOTAL PIC 9(4) VALUE 0.
       PROCEDURE DIVISION.
           PERFORM 3 TIMES
               ADD 10 TO WS-TOTAL
           END-PERFORM.
           DISPLAY WS-TOTAL.
           STOP RUN.
""",
"""public class Perftime2 {
    public static void main(String[] args) {
        int wsTotal = 0;
        for (int i = 0; i < 3; i++) {
            wsTotal = wsTotal + 10;
        }
        System.out.println(String.format("%04d", wsTotal));
    }
}
""")

# --- PERFORM VARYING + DISPLAY (2) ---
add("b028", "PERFORM_VARYING", "train",
"""       IDENTIFICATION DIVISION.
       PROGRAM-ID. PERFVAR1.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-I PIC 9(2) VALUE 0.
       01 WS-SUM PIC 9(4) VALUE 0.
       PROCEDURE DIVISION.
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 5
               ADD WS-I TO WS-SUM
           END-PERFORM.
           DISPLAY WS-SUM.
           STOP RUN.
""",
"""public class Perfvar1 {
    public static void main(String[] args) {
        int wsSum = 0;
        for (int wsI = 1; wsI <= 5; wsI = wsI + 1) {
            wsSum = wsSum + wsI;
        }
        System.out.println(String.format("%04d", wsSum));
    }
}
""")

add("b029", "PERFORM_VARYING", "train",
"""       IDENTIFICATION DIVISION.
       PROGRAM-ID. PERFVAR2.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-I PIC 9(2) VALUE 0.
       01 WS-PROD PIC 9(5) VALUE 1.
       PROCEDURE DIVISION.
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 4
               MULTIPLY WS-I BY WS-PROD
           END-PERFORM.
           DISPLAY WS-PROD.
           STOP RUN.
""",
"""public class Perfvar2 {
    public static void main(String[] args) {
        int wsProd = 1;
        for (int wsI = 1; wsI <= 4; wsI = wsI + 1) {
            wsProd = wsProd * wsI;
        }
        System.out.println(String.format("%05d", wsProd));
    }
}
""")

# --- 88-level condition + DISPLAY (1) ---
add("b030", "LEVEL88", "train",
"""       IDENTIFICATION DIVISION.
       PROGRAM-ID. LEVEL881.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-STATUS PIC X(1) VALUE "A".
           88 WS-ACTIVE VALUE "A".
           88 WS-CLOSED VALUE "C".
       PROCEDURE DIVISION.
           IF WS-ACTIVE
               DISPLAY "ACCOUNT IS ACTIVE"
           END-IF.
           IF WS-CLOSED
               DISPLAY "ACCOUNT IS CLOSED"
           END-IF.
           STOP RUN.
""",
"""public class Level881 {
    public static void main(String[] args) {
        String wsStatus = "A";
        boolean wsActive = wsStatus.equals("A");
        boolean wsClosed = wsStatus.equals("C");
        if (wsActive) {
            System.out.println("ACCOUNT IS ACTIVE");
        }
        if (wsClosed) {
            System.out.println("ACCOUNT IS CLOSED");
        }
    }
}
""")

# --- PIC X string handling + DISPLAY (1) ---
add("b031", "PICX", "train",
"""       IDENTIFICATION DIVISION.
       PROGRAM-ID. PICXTEST1.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-FIRST PIC X(5) VALUE "JOHN".
       01 WS-LAST PIC X(5) VALUE "SMITH".
       01 WS-FULL PIC X(11).
       PROCEDURE DIVISION.
           STRING WS-FIRST DELIMITED BY SPACE
                  " " DELIMITED BY SIZE
                  WS-LAST DELIMITED BY SPACE
                  INTO WS-FULL.
           DISPLAY WS-FULL.
           STOP RUN.
""",
"""public class Picxtest1 {
    public static void main(String[] args) {
        String wsFirst = "JOHN";
        String wsLast = "SMITH";
        String wsFull = String.format("%-11s", wsFirst + " " + wsLast);
        System.out.println(wsFull);
    }
}
""")

# --- simple OCCURS + DISPLAY (1) ---
add("b032", "OCCURS", "train",
"""       IDENTIFICATION DIVISION.
       PROGRAM-ID. OCCURSTEST1.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-NUMS.
           05 WS-NUM PIC 9(3) OCCURS 3 TIMES.
       01 WS-I PIC 9(1).
       01 WS-SUM PIC 9(4) VALUE 0.
       PROCEDURE DIVISION.
           MOVE 10 TO WS-NUM(1).
           MOVE 20 TO WS-NUM(2).
           MOVE 30 TO WS-NUM(3).
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 3
               ADD WS-NUM(WS-I) TO WS-SUM
           END-PERFORM.
           DISPLAY WS-SUM.
           STOP RUN.
""",
"""public class Occurstest1 {
    public static void main(String[] args) {
        int[] wsNum = new int[3];
        wsNum[0] = 10;
        wsNum[1] = 20;
        wsNum[2] = 30;
        int wsSum = 0;
        for (int i = 0; i < 3; i++) {
            wsSum = wsSum + wsNum[i];
        }
        System.out.println(String.format("%04d", wsSum));
    }
}
""")

# ============================================================
# VALIDATION (4) - simple 2-construct combos not seen in train
# ============================================================

add("b033", "MOVE+ADD", "validation",
"""       IDENTIFICATION DIVISION.
       PROGRAM-ID. VALCOMBO1.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-BASE PIC 9(4).
       01 WS-BONUS PIC 9(4) VALUE 15.
       PROCEDURE DIVISION.
           MOVE 200 TO WS-BASE.
           ADD WS-BONUS TO WS-BASE.
           DISPLAY WS-BASE.
           STOP RUN.
""",
"""public class Valcombo1 {
    public static void main(String[] args) {
        int wsBase = 200;
        int wsBonus = 15;
        wsBase = wsBase + wsBonus;
        System.out.println(String.format("%04d", wsBase));
    }
}
""")

add("b034", "IF+COMPUTE", "validation",
"""       IDENTIFICATION DIVISION.
       PROGRAM-ID. VALCOMBO2.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-QTY PIC 9(3) VALUE 12.
       01 WS-PRICE PIC 9(3) VALUE 8.
       01 WS-TOTAL PIC 9(5).
       PROCEDURE DIVISION.
           IF WS-QTY > 10
               COMPUTE WS-TOTAL = WS-QTY * WS-PRICE - 20
           ELSE
               COMPUTE WS-TOTAL = WS-QTY * WS-PRICE
           END-IF.
           DISPLAY WS-TOTAL.
           STOP RUN.
""",
"""public class Valcombo2 {
    public static void main(String[] args) {
        int wsQty = 12;
        int wsPrice = 8;
        int wsTotal;
        if (wsQty > 10) {
            wsTotal = wsQty * wsPrice - 20;
        } else {
            wsTotal = wsQty * wsPrice;
        }
        System.out.println(String.format("%05d", wsTotal));
    }
}
""")

add("b035", "PERFORM_TIMES+ADD", "validation",
"""       IDENTIFICATION DIVISION.
       PROGRAM-ID. VALCOMBO3.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-COUNTER PIC 9(4) VALUE 0.
       01 WS-STEP PIC 9(3) VALUE 7.
       PROCEDURE DIVISION.
           PERFORM 4 TIMES
               ADD WS-STEP TO WS-COUNTER
           END-PERFORM.
           DISPLAY WS-COUNTER.
           STOP RUN.
""",
"""public class Valcombo3 {
    public static void main(String[] args) {
        int wsCounter = 0;
        int wsStep = 7;
        for (int i = 0; i < 4; i++) {
            wsCounter = wsCounter + wsStep;
        }
        System.out.println(String.format("%04d", wsCounter));
    }
}
""")

add("b036", "EVALUATE+MULTIPLY", "validation",
"""       IDENTIFICATION DIVISION.
       PROGRAM-ID. VALCOMBO4.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-TIER PIC 9(1) VALUE 2.
       01 WS-BASE PIC 9(4) VALUE 100.
       01 WS-RESULT PIC 9(5).
       PROCEDURE DIVISION.
           EVALUATE WS-TIER
               WHEN 1
                   MULTIPLY WS-BASE BY 1 GIVING WS-RESULT
               WHEN 2
                   MULTIPLY WS-BASE BY 2 GIVING WS-RESULT
               WHEN OTHER
                   MULTIPLY WS-BASE BY 3 GIVING WS-RESULT
           END-EVALUATE.
           DISPLAY WS-RESULT.
           STOP RUN.
""",
"""public class Valcombo4 {
    public static void main(String[] args) {
        int wsTier = 2;
        int wsBase = 100;
        int wsResult;
        switch (wsTier) {
            case 1:
                wsResult = wsBase * 1;
                break;
            case 2:
                wsResult = wsBase * 2;
                break;
            default:
                wsResult = wsBase * 3;
        }
        System.out.println(String.format("%05d", wsResult));
    }
}
""")

# ============================================================
# TEST / HOLD-OUT (4) - compositional combinations never seen
# anywhere in train or validation
# ============================================================

add("b037", "MOVE+IF+ADD", "test",
"""       IDENTIFICATION DIVISION.
       PROGRAM-ID. HOLDOUT1.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-BALANCE PIC 9(5).
       01 WS-DEPOSIT PIC 9(4) VALUE 250.
       PROCEDURE DIVISION.
           MOVE 1000 TO WS-BALANCE.
           IF WS-DEPOSIT > 0
               ADD WS-DEPOSIT TO WS-BALANCE
           END-IF.
           DISPLAY WS-BALANCE.
           STOP RUN.
""",
"""public class Holdout1 {
    public static void main(String[] args) {
        int wsBalance = 1000;
        int wsDeposit = 250;
        if (wsDeposit > 0) {
            wsBalance = wsBalance + wsDeposit;
        }
        System.out.println(String.format("%05d", wsBalance));
    }
}
""")

add("b038", "PERFORM_VARYING+COMPUTE", "test",
"""       IDENTIFICATION DIVISION.
       PROGRAM-ID. HOLDOUT2.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-I PIC 9(2) VALUE 0.
       01 WS-TOTAL PIC 9(5) VALUE 0.
       01 WS-STEP PIC 9(4).
       PROCEDURE DIVISION.
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 3
               COMPUTE WS-STEP = WS-I * WS-I
               ADD WS-STEP TO WS-TOTAL
           END-PERFORM.
           DISPLAY WS-TOTAL.
           STOP RUN.
""",
"""public class Holdout2 {
    public static void main(String[] args) {
        int wsTotal = 0;
        int wsStep;
        for (int wsI = 1; wsI <= 3; wsI = wsI + 1) {
            wsStep = wsI * wsI;
            wsTotal = wsTotal + wsStep;
        }
        System.out.println(String.format("%05d", wsTotal));
    }
}
""")

add("b039", "NESTED_IF+LEVEL88", "test",
"""       IDENTIFICATION DIVISION.
       PROGRAM-ID. HOLDOUT3.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-STATUS PIC X(1) VALUE "F".
           88 WS-FROZEN VALUE "F".
       01 WS-BAL PIC S9(6) VALUE 300.
       PROCEDURE DIVISION.
           IF WS-FROZEN
               DISPLAY "FROZEN - NO ACTION"
           ELSE
               IF WS-BAL > 0
                   DISPLAY "ACTIVE POSITIVE"
               ELSE
                   DISPLAY "ACTIVE NONPOSITIVE"
               END-IF
           END-IF.
           STOP RUN.
""",
"""public class Holdout3 {
    public static void main(String[] args) {
        String wsStatus = "F";
        boolean wsFrozen = wsStatus.equals("F");
        int wsBal = 300;
        if (wsFrozen) {
            System.out.println("FROZEN - NO ACTION");
        } else {
            if (wsBal > 0) {
                System.out.println("ACTIVE POSITIVE");
            } else {
                System.out.println("ACTIVE NONPOSITIVE");
            }
        }
    }
}
""")

add("b040", "EVALUATE+SUBTRACT+DIVIDE", "test",
"""       IDENTIFICATION DIVISION.
       PROGRAM-ID. HOLDOUT4.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-TYPE PIC X(1) VALUE "S".
       01 WS-AMOUNT PIC 9(5) VALUE 500.
       01 WS-FEE PIC 9(4) VALUE 50.
       01 WS-SHARES PIC 9(3) VALUE 5.
       01 WS-NET PIC 9(5).
       01 WS-PERSHARE PIC 9(5).
       PROCEDURE DIVISION.
           EVALUATE WS-TYPE
               WHEN "S"
                   SUBTRACT WS-FEE FROM WS-AMOUNT GIVING WS-NET
                   DIVIDE WS-NET BY WS-SHARES GIVING WS-PERSHARE
               WHEN OTHER
                   MOVE 0 TO WS-PERSHARE
           END-EVALUATE.
           DISPLAY WS-PERSHARE.
           STOP RUN.
""",
"""public class Holdout4 {
    public static void main(String[] args) {
        String wsType = "S";
        int wsAmount = 500;
        int wsFee = 50;
        int wsShares = 5;
        int wsNet;
        int wsPerShare;
        switch (wsType) {
            case "S":
                wsNet = wsAmount - wsFee;
                wsPerShare = wsNet / wsShares;
                break;
            default:
                wsPerShare = 0;
        }
        System.out.println(String.format("%05d", wsPerShare));
    }
}
""")
