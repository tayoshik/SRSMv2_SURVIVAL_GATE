public class Holdout3 {
    public static void main(String[] args) {
        String wsStatus = "F";
        boolean wsFrozen = wsStatus.equals("F");
        int wsBal = 300;
        if (wsFrozen) {
            System.out.println("FROZEN - NO ACTION");
        } else {
            if (wsBal > 0) {
                System.out.println("ACTIVE POSITIVE");
            } else {
                System.out.println("ACTIVE NONPOSITIVE");
            }
        }
    }
}
