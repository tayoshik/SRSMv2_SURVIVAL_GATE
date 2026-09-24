       IDENTIFICATION DIVISION.
       PROGRAM-ID. EVPERF1.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-TIER PIC 9(1) VALUE 1.
       01 WS-PER-ITER PIC 9(5).
       01 WS-TOTAL PIC 9(6) VALUE 0.
       PROCEDURE DIVISION.
           EVALUATE WS-TIER
               WHEN 1
                   MOVE 50 TO WS-PER-ITER
               WHEN 2
                   MOVE 100 TO WS-PER-ITER
               WHEN OTHER
                   MOVE 150 TO WS-PER-ITER
           END-EVALUATE.
           PERFORM 4 TIMES
               ADD WS-PER-ITER TO WS-TOTAL
           END-PERFORM.
           DISPLAY WS-TOTAL.
           STOP RUN.
