public class L88Ifm5 {
    public static void main(String[] args) {
        String wsStatus = "A";
        boolean wsActive = wsStatus.equals("A");
        int wsBal = 999;
        String wsMsg;
        if (wsActive) {
            if (wsBal > 1000) {
                wsMsg = "ACTIVE HIGH    ";
            } else {
                wsMsg = "ACTIVE LOW     ";
            }
        } else {
            wsMsg = "INACTIVE       ";
        }
        System.out.println(wsMsg);
    }
}
