public class L88Ifm1 {
    public static void main(String[] args) {
        String wsStatus = "A";
        boolean wsActive = wsStatus.equals("A");
        int wsBal = 1500;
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
