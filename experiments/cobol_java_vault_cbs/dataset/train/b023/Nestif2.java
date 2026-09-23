public class Nestif2 {
    public static void main(String[] args) {
        int wsBal = 500;
        String wsStatus = "A";
        if (wsStatus.equals("A")) {
            if (wsBal > 0) {
                System.out.println("ACTIVE POSITIVE");
            } else {
                System.out.println("ACTIVE NONPOSITIVE");
            }
        } else {
            System.out.println("INACTIVE");
        }
    }
}
