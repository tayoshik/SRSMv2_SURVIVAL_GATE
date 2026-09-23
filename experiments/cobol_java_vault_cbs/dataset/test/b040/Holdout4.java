public class Holdout4 {
    public static void main(String[] args) {
        String wsType = "S";
        int wsAmount = 500;
        int wsFee = 50;
        int wsShares = 5;
        int wsNet;
        int wsPerShare;
        switch (wsType) {
            case "S":
                wsNet = wsAmount - wsFee;
                wsPerShare = wsNet / wsShares;
                break;
            default:
                wsPerShare = 0;
        }
        System.out.println(String.format("%05d", wsPerShare));
    }
}
