public class Evperf2 {
    public static void main(String[] args) {
        int wsTier = 2;
        int wsPerIter;
        switch (wsTier) {
            case 1: wsPerIter = 30; break;
            case 2: wsPerIter = 60; break;
            default: wsPerIter = 90;
        }
        int wsTotal = 0;
        for (int i = 0; i < 5; i++) {
            wsTotal = wsTotal + wsPerIter;
        }
        System.out.println(String.format("%06d", wsTotal));
    }
}
