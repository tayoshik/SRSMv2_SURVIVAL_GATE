public class Pvifadd1 {
    public static void main(String[] args) {
        int wsTotal = 0;
        for (int wsI = 1; wsI <= 10; wsI = wsI + 1) {
            if (wsI > 5) {
                wsTotal = wsTotal + wsI;
            }
        }
        System.out.println(String.format("%05d", wsTotal));
    }
}
