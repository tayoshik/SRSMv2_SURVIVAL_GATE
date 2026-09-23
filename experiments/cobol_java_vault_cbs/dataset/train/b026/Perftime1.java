public class Perftime1 {
    public static void main(String[] args) {
        int wsSum = 0;
        for (int i = 0; i < 5; i++) {
            wsSum = wsSum + 1;
        }
        System.out.println(String.format("%04d", wsSum));
    }
}
