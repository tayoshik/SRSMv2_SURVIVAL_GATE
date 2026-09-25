       IDENTIFICATION DIVISION.
       PROGRAM-ID. OCCIFSCH2.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-NUMS.
           05 WS-NUM PIC 9(4) OCCURS 3 TIMES.
       01 WS-TARGET PIC 9(4) VALUE 5.
       01 WS-I PIC 9(2) VALUE 0.
       01 WS-FOUND PIC X(1) VALUE "N".
       PROCEDURE DIVISION.
           MOVE 1 TO WS-NUM(1).
           MOVE 2 TO WS-NUM(2).
           MOVE 3 TO WS-NUM(3).
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 3
               IF WS-NUM(WS-I) = WS-TARGET
                   MOVE "Y" TO WS-FOUND
               END-IF
           END-PERFORM.
           DISPLAY WS-FOUND.
           STOP RUN.
