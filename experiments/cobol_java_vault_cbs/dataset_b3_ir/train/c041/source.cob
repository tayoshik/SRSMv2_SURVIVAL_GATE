       IDENTIFICATION DIVISION.
       PROGRAM-ID. EVPERF2.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-TIER PIC 9(1) VALUE 2.
       01 WS-PER-ITER PIC 9(5).
       01 WS-TOTAL PIC 9(6) VALUE 0.
       PROCEDURE DIVISION.
           EVALUATE WS-TIER
               WHEN 1
                   MOVE 30 TO WS-PER-ITER
               WHEN 2
                   MOVE 60 TO WS-PER-ITER
               WHEN OTHER
                   MOVE 90 TO WS-PER-ITER
           END-EVALUATE.
           PERFORM 5 TIMES
               ADD WS-PER-ITER TO WS-TOTAL
           END-PERFORM.
           DISPLAY WS-TOTAL.
           STOP RUN.
