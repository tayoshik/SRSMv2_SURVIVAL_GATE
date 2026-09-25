       IDENTIFICATION DIVISION.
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
