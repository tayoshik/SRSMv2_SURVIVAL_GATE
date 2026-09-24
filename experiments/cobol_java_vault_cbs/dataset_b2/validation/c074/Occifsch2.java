public class Occifsch2 {
    public static void main(String[] args) {
        int[] wsNum = new int[3];
        wsNum[0] = 1;
        wsNum[1] = 2;
        wsNum[2] = 3;
        int wsTarget = 5;
        String wsFound = "N";
        for (int i = 0; i < 3; i++) {
            if (wsNum[i] == wsTarget) {
                wsFound = "Y";
            }
        }
        System.out.println(wsFound);
    }
}
