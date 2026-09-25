       IDENTIFICATION DIVISION.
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
