public class Nestif1 {
    public static void main(String[] args) {
        int wsAge = 15;
        String wsHasPermit = "Y";
        if (wsAge >= 18) {
            System.out.println("ADULT");
        } else {
            if (wsHasPermit.equals("Y")) {
                System.out.println("MINOR WITH PERMIT");
            } else {
                System.out.println("MINOR NO PERMIT");
            }
        }
    }
}
