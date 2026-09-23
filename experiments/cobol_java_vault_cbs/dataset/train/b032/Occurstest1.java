public class Occurstest1 {
    public static void main(String[] args) {
        int[] wsNum = new int[3];
        wsNum[0] = 10;
        wsNum[1] = 20;
        wsNum[2] = 30;
        int wsSum = 0;
        for (int i = 0; i < 3; i++) {
            wsSum = wsSum + wsNum[i];
        }
        System.out.println(String.format("%04d", wsSum));
    }
}
