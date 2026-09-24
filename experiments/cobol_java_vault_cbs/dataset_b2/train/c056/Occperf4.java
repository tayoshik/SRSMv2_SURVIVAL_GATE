public class Occperf4 {
    public static void main(String[] args) {
        int[] wsNum = new int[5];
        wsNum[0] = 1;
        wsNum[1] = 2;
        wsNum[2] = 3;
        wsNum[3] = 4;
        wsNum[4] = 5;
        int wsSum = 0;
        for (int i = 0; i < 5; i++) {
            wsSum = wsSum + wsNum[i];
        }
        System.out.println(String.format("%06d", wsSum));
    }
}
