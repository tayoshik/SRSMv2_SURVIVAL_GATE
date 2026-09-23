public class Holdout2 {
    public static void main(String[] args) {
        int wsTotal = 0;
        int wsStep;
        for (int wsI = 1; wsI <= 3; wsI = wsI + 1) {
            wsStep = wsI * wsI;
            wsTotal = wsTotal + wsStep;
        }
        System.out.println(String.format("%05d", wsTotal));
    }
}
