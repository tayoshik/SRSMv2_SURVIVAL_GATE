       IDENTIFICATION DIVISION.
       PROGRAM-ID. OCCPERF4.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-NUMS.
           05 WS-NUM PIC 9(4) OCCURS 5 TIMES.
       01 WS-I PIC 9(2) VALUE 0.
       01 WS-SUM PIC 9(6) VALUE 0.
       PROCEDURE DIVISION.
           MOVE 1 TO WS-NUM(1).
           MOVE 2 TO WS-NUM(2).
           MOVE 3 TO WS-NUM(3).
           MOVE 4 TO WS-NUM(4).
           MOVE 5 TO WS-NUM(5).
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 5
               ADD WS-NUM(WS-I) TO WS-SUM
           END-PERFORM.
           DISPLAY WS-SUM.
           STOP RUN.
