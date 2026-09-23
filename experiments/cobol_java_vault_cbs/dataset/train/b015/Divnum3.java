public class Divnum3 {
    public static void main(String[] args) {
        int wsA = 17;
        int wsB = 5;
        int wsQ = wsA / wsB;
        int wsR = wsA % wsB;
        System.out.println(String.format("%04d", wsQ));
        System.out.println(String.format("%04d", wsR));
    }
}
