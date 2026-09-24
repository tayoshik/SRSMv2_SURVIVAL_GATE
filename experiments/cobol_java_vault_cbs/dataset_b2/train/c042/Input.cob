       IDENTIFICATION DIVISION.
       PROGRAM-ID. EVPERF3.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-TIER PIC 9(1) VALUE 3.
       01 WS-PER-ITER PIC 9(5).
       01 WS-TOTAL PIC 9(6) VALUE 0.
       PROCEDURE DIVISION.
           EVALUATE WS-TIER
               WHEN 1
                   MOVE 20 TO WS-PER-ITER
               WHEN 2
                   MOVE 40 TO WS-PER-ITER
               WHEN OTHER
                   MOVE 60 TO WS-PER-ITER
           END-EVALUATE.
           PERFORM 3 TIMES
               ADD WS-PER-ITER TO WS-TOTAL
           END-PERFORM.
           DISPLAY WS-TOTAL.
           STOP RUN.
