public class Occifsch1 {
    public static void main(String[] args) {
        int[] wsNum = new int[3];
        wsNum[0] = 10;
        wsNum[1] = 20;
        wsNum[2] = 30;
        int wsTarget = 20;
        String wsFound = "N";
        for (int i = 0; i < 3; i++) {
            if (wsNum[i] == wsTarget) {
                wsFound = "Y";
            }
        }
        System.out.println(wsFound);
    }
}
