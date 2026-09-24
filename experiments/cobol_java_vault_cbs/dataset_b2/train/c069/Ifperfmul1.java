public class Ifperfmul1 {
    public static void main(String[] args) {
        int wsQty = 15;
        int wsUnit = 100;
        int wsMult;
        if (wsQty > 10) {
            wsMult = 2;
        } else {
            wsMult = 1;
        }
        int wsTotal = 0;
        for (int i = 0; i < 3; i++) {
            wsTotal = wsTotal + (wsUnit * wsMult);
        }
        System.out.println(String.format("%07d", wsTotal));
    }
}
