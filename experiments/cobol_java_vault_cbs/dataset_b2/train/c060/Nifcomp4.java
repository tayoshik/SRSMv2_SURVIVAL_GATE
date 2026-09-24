public class Nifcomp4 {
    public static void main(String[] args) {
        int wsA = 75;
        int wsB = 25;
        int wsC = 4;
        int wsResult;
        if (wsA > wsB) {
            wsResult = (wsA - wsB) * wsC;
        } else {
            wsResult = (wsB - wsA) + wsC;
        }
        System.out.println(String.format("%06d", wsResult));
    }
}
