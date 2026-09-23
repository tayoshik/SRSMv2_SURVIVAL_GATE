       IDENTIFICATION DIVISION.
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
