       IDENTIFICATION DIVISION.
       PROGRAM-ID. NIFCOMP4.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-A PIC 9(4) VALUE 75.
       01 WS-B PIC 9(4) VALUE 25.
       01 WS-C PIC 9(4) VALUE 4.
       01 WS-RESULT PIC 9(6).
       PROCEDURE DIVISION.
           IF WS-A > WS-B
               COMPUTE WS-RESULT = (WS-A - WS-B) * WS-C
           ELSE
               COMPUTE WS-RESULT = (WS-B - WS-A) + WS-C
           END-IF.
           DISPLAY WS-RESULT.
           STOP RUN.
