       IDENTIFICATION DIVISION.
       PROGRAM-ID. MOVEMULT1.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-A PIC 9(3).
       01 WS-B PIC 9(3).
       PROCEDURE DIVISION.
           MOVE 7 TO WS-A.
           MOVE WS-A TO WS-B.
           DISPLAY WS-A.
           DISPLAY WS-B.
           STOP RUN.
