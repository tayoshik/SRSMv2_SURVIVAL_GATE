       IDENTIFICATION DIVISION.
       PROGRAM-ID. L88IFM1.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-STATUS PIC X(1) VALUE "A".
           88 WS-ACTIVE VALUE "A".
       01 WS-BAL PIC S9(6) VALUE 1500.
       01 WS-MSG PIC X(15).
       PROCEDURE DIVISION.
           IF WS-ACTIVE
               IF WS-BAL > 1000
                   MOVE "ACTIVE HIGH    " TO WS-MSG
               ELSE
                   MOVE "ACTIVE LOW     " TO WS-MSG
               END-IF
           ELSE
               MOVE "INACTIVE       " TO WS-MSG
           END-IF.
           DISPLAY WS-MSG.
           STOP RUN.
