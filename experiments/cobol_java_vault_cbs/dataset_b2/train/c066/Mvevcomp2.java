public class Mvevcomp2 {
    public static void main(String[] args) {
        int wsCode = 2;
        int wsX = 6;
        int wsY = 7;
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
