public class Perftime2 {
    public static void main(String[] args) {
        int wsTotal = 0;
        for (int i = 0; i < 3; i++) {
            wsTotal = wsTotal + 10;
        }
        System.out.println(String.format("%04d", wsTotal));
    }
}
