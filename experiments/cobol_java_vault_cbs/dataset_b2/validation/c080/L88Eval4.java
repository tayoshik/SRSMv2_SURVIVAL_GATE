public class L88Eval4 {
    public static void main(String[] args) {
        String wsStatus = "X";
        boolean wsActive = wsStatus.equals("A");
        boolean wsFrozen = wsStatus.equals("F");
        boolean wsClosed = wsStatus.equals("C");
        if (wsActive) {
            System.out.println("PROCESS ACTIVE");
        } else if (wsFrozen) {
            System.out.println("PROCESS FROZEN");
        } else if (wsClosed) {
            System.out.println("PROCESS CLOSED");
        } else {
            System.out.println("PROCESS UNKNOWN");
        }
    }
}
