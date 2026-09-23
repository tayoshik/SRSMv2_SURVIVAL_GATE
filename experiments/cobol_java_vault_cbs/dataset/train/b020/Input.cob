       IDENTIFICATION DIVISION.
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
