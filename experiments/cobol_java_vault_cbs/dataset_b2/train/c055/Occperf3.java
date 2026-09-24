public class Occperf3 {
    public static void main(String[] args) {
        int[] wsNum = new int[2];
        wsNum[0] = 100;
        wsNum[1] = 200;
        int wsSum = 0;
        for (int i = 0; i < 2; i++) {
            wsSum = wsSum + wsNum[i];
        }
        System.out.println(String.format("%06d", wsSum));
    }
}
