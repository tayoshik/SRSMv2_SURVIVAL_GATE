public class Evsubdiv4 {
    public static void main(String[] args) {
        String wsKind = "S";
        int wsAmount = 300;
        int wsFee = 30;
        int wsDivisor = 3;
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
