public class Occperf2 {
    public static void main(String[] args) {
        int[] wsNum = new int[4];
        wsNum[0] = 5;
        wsNum[1] = 15;
        wsNum[2] = 25;
        wsNum[3] = 35;
        int wsSum = 0;
        for (int i = 0; i < 4; i++) {
            wsSum = wsSum + wsNum[i];
        }
        System.out.println(String.format("%06d", wsSum));
    }
}
