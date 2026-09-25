       IDENTIFICATION DIVISION.
       PROGRAM-ID. IFPERFMUL1.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-QTY PIC 9(3) VALUE 15.
       01 WS-UNIT PIC 9(4) VALUE 100.
       01 WS-MULT PIC 9(1).
       01 WS-TOTAL PIC 9(7) VALUE 0.
       PROCEDURE DIVISION.
           IF WS-QTY > 10
               MOVE 2 TO WS-MULT
           ELSE
               MOVE 1 TO WS-MULT
           END-IF.
           PERFORM 3 TIMES
               COMPUTE WS-TOTAL = WS-TOTAL + (WS-UNIT * WS-MULT)
           END-PERFORM.
           DISPLAY WS-TOTAL.
           STOP RUN.
