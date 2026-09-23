       IDENTIFICATION DIVISION.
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
