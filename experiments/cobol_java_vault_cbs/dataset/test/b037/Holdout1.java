public class Holdout1 {
    public static void main(String[] args) {
        int wsBalance = 1000;
        int wsDeposit = 250;
        if (wsDeposit > 0) {
            wsBalance = wsBalance + wsDeposit;
        }
        System.out.println(String.format("%05d", wsBalance));
    }
}
