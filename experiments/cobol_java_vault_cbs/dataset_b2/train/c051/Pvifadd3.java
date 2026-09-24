public class Pvifadd3 {
    public static void main(String[] args) {
        int wsTotal = 0;
        for (int wsI = 1; wsI <= 8; wsI = wsI + 1) {
            if (wsI > 3) {
                wsTotal = wsTotal + wsI;
            }
        }
        System.out.println(String.format("%05d", wsTotal));
    }
}
