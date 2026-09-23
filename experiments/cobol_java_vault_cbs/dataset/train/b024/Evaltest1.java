public class Evaltest1 {
    public static void main(String[] args) {
        String wsCode = "B";
        switch (wsCode) {
            case "A":
                System.out.println("ALPHA");
                break;
            case "B":
                System.out.println("BETA");
                break;
            default:
                System.out.println("UNKNOWN");
        }
    }
}
