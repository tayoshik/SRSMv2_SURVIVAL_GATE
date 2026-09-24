public class Pvifadd4 {
    public static void main(String[] args) {
        int wsTotal = 0;
        for (int wsI = 1; wsI <= 12; wsI = wsI + 1) {
            if (wsI > 6) {
                wsTotal = wsTotal + wsI;
            }
        }
        System.out.println(String.format("%05d", wsTotal));
    }
}
