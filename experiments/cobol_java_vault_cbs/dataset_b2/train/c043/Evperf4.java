public class Evperf4 {
    public static void main(String[] args) {
        int wsTier = 1;
        int wsPerIter;
        switch (wsTier) {
            case 1: wsPerIter = 15; break;
            case 2: wsPerIter = 30; break;
            default: wsPerIter = 45;
        }
        int wsTotal = 0;
        for (int i = 0; i < 6; i++) {
            wsTotal = wsTotal + wsPerIter;
        }
        System.out.println(String.format("%06d", wsTotal));
    }
}
