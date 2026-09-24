public class Subnum3 {
    public static void main(String[] args) {
        int wsA = 10;
        int wsB = 25;
        int wsC = wsA - wsB;
        String sign = wsC < 0 ? "-" : "+";
        System.out.println(sign + String.format("%04d", Math.abs(wsC)));
    }
}
