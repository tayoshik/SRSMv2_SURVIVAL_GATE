public class Evperf1 {
    public static void main(String[] args) {
        int wsTier = 1;
        int wsPerIter;
        switch (wsTier) {
            case 1: wsPerIter = 50; break;
            case 2: wsPerIter = 100; break;
            default: wsPerIter = 150;
        }
        int wsTotal = 0;
        for (int i = 0; i < 4; i++) {
            wsTotal = wsTotal + wsPerIter;
        }
        System.out.println(String.format("%06d", wsTotal));
    }
}
