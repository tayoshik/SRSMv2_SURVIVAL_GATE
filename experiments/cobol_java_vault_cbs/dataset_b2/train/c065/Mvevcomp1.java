public class Mvevcomp1 {
    public static void main(String[] args) {
        int wsCode = 1;
        int wsX = 10;
        int wsY = 20;
        int wsResult;
        switch (wsCode) {
            case 1:
                wsResult = wsX + wsY;
                break;
            case 2:
                wsResult = wsX * wsY;
                break;
            default:
                if (wsX > wsY) {
                    wsResult = wsX - wsY;
                } else {
                    wsResult = wsY - wsX;
                }
        }
        System.out.println(String.format("%06d", wsResult));
    }
}
