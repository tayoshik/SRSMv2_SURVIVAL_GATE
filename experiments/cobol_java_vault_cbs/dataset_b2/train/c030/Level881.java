public class Level881 {
    public static void main(String[] args) {
        String wsStatus = "A";
        boolean wsActive = wsStatus.equals("A");
        boolean wsClosed = wsStatus.equals("C");
        if (wsActive) {
            System.out.println("ACCOUNT IS ACTIVE");
        }
        if (wsClosed) {
            System.out.println("ACCOUNT IS CLOSED");
        }
    }
}
