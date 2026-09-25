       IDENTIFICATION DIVISION.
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
