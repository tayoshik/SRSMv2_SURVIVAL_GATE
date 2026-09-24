public class Mvevcomp4 {
    public static void main(String[] args) {
        int wsCode = 3;
        int wsX = 10;
        int wsY = 40;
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
