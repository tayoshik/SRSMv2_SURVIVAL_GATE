       IDENTIFICATION DIVISION.
       PROGRAM-ID. EVALTEST1.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-CODE PIC X(1) VALUE "B".
       PROCEDURE DIVISION.
           EVALUATE WS-CODE
               WHEN "A"
                   DISPLAY "ALPHA"
               WHEN "B"
                   DISPLAY "BETA"
               WHEN OTHER
                   DISPLAY "UNKNOWN"
           END-EVALUATE.
           STOP RUN.
