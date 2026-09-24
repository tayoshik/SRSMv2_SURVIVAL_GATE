public class Occifsch3 {
    public static void main(String[] args) {
        int[] wsNum = new int[3];
        wsNum[0] = 7;
        wsNum[1] = 14;
        wsNum[2] = 21;
        int wsTarget = 21;
        String wsFound = "N";
        for (int i = 0; i < 3; i++) {
            if (wsNum[i] == wsTarget) {
                wsFound = "Y";
            }
        }
        System.out.println(wsFound);
    }
}
