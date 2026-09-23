public class Valcombo2 {
    public static void main(String[] args) {
        int wsQty = 12;
        int wsPrice = 8;
        int wsTotal;
        if (wsQty > 10) {
            wsTotal = wsQty * wsPrice - 20;
        } else {
            wsTotal = wsQty * wsPrice;
        }
        System.out.println(String.format("%05d", wsTotal));
    }
}
