public class Occifsch4 {
    public static void main(String[] args) {
        int[] wsNum = new int[3];
        wsNum[0] = 8;
        wsNum[1] = 16;
        wsNum[2] = 24;
        int wsTarget = 99;
        String wsFound = "N";
        for (int i = 0; i < 3; i++) {
            if (wsNum[i] == wsTarget) {
                wsFound = "Y";
            }
        }
        System.out.println(wsFound);
    }
}
