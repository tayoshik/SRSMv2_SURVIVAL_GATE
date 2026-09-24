public class Evsubdiv3 {
    public static void main(String[] args) {
        String wsKind = "X";
        int wsAmount = 200;
        int wsFee = 20;
        int wsDivisor = 2;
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
