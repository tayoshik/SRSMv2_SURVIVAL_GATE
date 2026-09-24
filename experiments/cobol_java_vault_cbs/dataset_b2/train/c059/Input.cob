       IDENTIFICATION DIVISION.
       PROGRAM-ID. NIFCOMP3.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-A PIC 9(4) VALUE 100.
       01 WS-B PIC 9(4) VALUE 100.
       01 WS-C PIC 9(4) VALUE 5.
       01 WS-RESULT PIC 9(6).
       PROCEDURE DIVISION.
           IF WS-A > WS-B
               COMPUTE WS-RESULT = (WS-A - WS-B) * WS-C
           ELSE
               COMPUTE WS-RESULT = (WS-B - WS-A) + WS-C
           END-IF.
           DISPLAY WS-RESULT.
           STOP RUN.
