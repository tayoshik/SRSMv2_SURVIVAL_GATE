public class Perfvar2 {
    public static void main(String[] args) {
        int wsProd = 1;
        for (int wsI = 1; wsI <= 4; wsI = wsI + 1) {
            wsProd = wsProd * wsI;
        }
        System.out.println(String.format("%05d", wsProd));
    }
}
