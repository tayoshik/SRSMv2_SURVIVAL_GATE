public class Valcombo3 {
    public static void main(String[] args) {
        int wsCounter = 0;
        int wsStep = 7;
        for (int i = 0; i < 4; i++) {
            wsCounter = wsCounter + wsStep;
        }
        System.out.println(String.format("%04d", wsCounter));
    }
}
