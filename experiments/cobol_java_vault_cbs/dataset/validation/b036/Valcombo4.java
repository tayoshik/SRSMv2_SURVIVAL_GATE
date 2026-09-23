public class Valcombo4 {
    public static void main(String[] args) {
        int wsTier = 2;
        int wsBase = 100;
        int wsResult;
        switch (wsTier) {
            case 1:
                wsResult = wsBase * 1;
                break;
            case 2:
                wsResult = wsBase * 2;
                break;
            default:
                wsResult = wsBase * 3;
        }
        System.out.println(String.format("%05d", wsResult));
    }
}
