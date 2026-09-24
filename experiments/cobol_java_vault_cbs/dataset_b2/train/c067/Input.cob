       IDENTIFICATION DIVISION.
       PROGRAM-ID. MVEVCOMP3.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-CODE PIC 9(1).
       01 WS-X PIC 9(4) VALUE 50.
       01 WS-Y PIC 9(4) VALUE 30.
       01 WS-RESULT PIC 9(6).
       PROCEDURE DIVISION.
           MOVE 3 TO WS-CODE.
           EVALUATE WS-CODE
               WHEN 1
                   COMPUTE WS-RESULT = WS-X + WS-Y
               WHEN 2
                   COMPUTE WS-RESULT = WS-X * WS-Y
               WHEN OTHER
                   IF WS-X > WS-Y
                       COMPUTE WS-RESULT = WS-X - WS-Y
                   ELSE
                       COMPUTE WS-RESULT = WS-Y - WS-X
                   END-IF
           END-EVALUATE.
           DISPLAY WS-RESULT.
           STOP RUN.
