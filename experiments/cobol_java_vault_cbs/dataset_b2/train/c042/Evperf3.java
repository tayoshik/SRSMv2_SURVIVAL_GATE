public class Evperf3 {
    public static void main(String[] args) {
        int wsTier = 3;
        int wsPerIter;
        switch (wsTier) {
            case 1: wsPerIter = 20; break;
            case 2: wsPerIter = 40; break;
            default: wsPerIter = 60;
        }
        int wsTotal = 0;
        for (int i = 0; i < 3; i++) {
            wsTotal = wsTotal + wsPerIter;
        }
        System.out.println(String.format("%06d", wsTotal));
    }
}
