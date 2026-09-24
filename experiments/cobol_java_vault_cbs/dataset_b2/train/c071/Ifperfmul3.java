public class Ifperfmul3 {
    public static void main(String[] args) {
        int wsQty = 20;
        int wsUnit = 10;
        int wsMult;
        if (wsQty > 10) {
            wsMult = 2;
        } else {
            wsMult = 1;
        }
        int wsTotal = 0;
        for (int i = 0; i < 5; i++) {
            wsTotal = wsTotal + (wsUnit * wsMult);
        }
        System.out.println(String.format("%07d", wsTotal));
    }
}
