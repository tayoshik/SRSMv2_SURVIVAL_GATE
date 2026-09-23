public class Mulnum3 {
    public static void main(String[] args) {
        int wsRate = 5;
        int wsQty = 20;
        int wsTotal = wsRate * wsQty;
        System.out.println(String.format("%05d", wsTotal));
    }
}
