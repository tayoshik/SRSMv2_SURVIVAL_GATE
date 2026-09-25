       IDENTIFICATION DIVISION.
       PROGRAM-ID. L88EVAL3.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-STATUS PIC X(1) VALUE "C".
           88 WS-ACTIVE VALUE "A".
           88 WS-FROZEN VALUE "F".
           88 WS-CLOSED VALUE "C".
       PROCEDURE DIVISION.
           EVALUATE TRUE
               WHEN WS-ACTIVE
                   DISPLAY "PROCESS ACTIVE"
               WHEN WS-FROZEN
                   DISPLAY "PROCESS FROZEN"
               WHEN WS-CLOSED
                   DISPLAY "PROCESS CLOSED"
               WHEN OTHER
                   DISPLAY "PROCESS UNKNOWN"
           END-EVALUATE.
           STOP RUN.
