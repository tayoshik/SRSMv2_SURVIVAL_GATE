       IDENTIFICATION DIVISION.
       PROGRAM-ID. PVIFADD3.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-I PIC 9(3) VALUE 0.
       01 WS-TOTAL PIC 9(5) VALUE 0.
       PROCEDURE DIVISION.
           PERFORM VARYING WS-I FROM 1 BY 1 UNTIL WS-I > 8
               IF WS-I > 3
                   ADD WS-I TO WS-TOTAL
               END-IF
           END-PERFORM.
           DISPLAY WS-TOTAL.
           STOP RUN.
