public class Perfvar1 {
    public static void main(String[] args) {
        int wsSum = 0;
        for (int wsI = 1; wsI <= 5; wsI = wsI + 1) {
            wsSum = wsSum + wsI;
        }
        System.out.println(String.format("%04d", wsSum));
    }
}
