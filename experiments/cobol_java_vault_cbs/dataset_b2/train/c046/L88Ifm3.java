public class L88Ifm3 {
    public static void main(String[] args) {
        String wsStatus = "C";
        boolean wsActive = wsStatus.equals("A");
        int wsBal = 100;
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
