public class Evsubdiv2 {
    public static void main(String[] args) {
        String wsKind = "S";
        int wsAmount = 1000;
        int wsFee = 100;
        int wsDivisor = 10;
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
