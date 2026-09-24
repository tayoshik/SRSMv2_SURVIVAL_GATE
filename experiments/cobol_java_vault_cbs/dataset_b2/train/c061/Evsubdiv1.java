public class Evsubdiv1 {
    public static void main(String[] args) {
        String wsKind = "S";
        int wsAmount = 500;
        int wsFee = 50;
        int wsDivisor = 5;
        int wsResult;
        switch (wsKind) {
            case "S":
                int wsNet = wsAmount - wsFee;
                wsResult = wsNet / wsDivisor;
                break;
            default:
                wsResult = 0;
        }
        System.out.println(String.format("%06d", wsResult));
    }
}
