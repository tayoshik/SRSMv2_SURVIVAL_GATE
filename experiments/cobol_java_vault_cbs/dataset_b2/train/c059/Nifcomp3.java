public class Nifcomp3 {
    public static void main(String[] args) {
        int wsA = 100;
        int wsB = 100;
        int wsC = 5;
        int wsResult;
        if (wsA > wsB) {
            wsResult = (wsA - wsB) * wsC;
        } else {
            wsResult = (wsB - wsA) + wsC;
        }
        System.out.println(String.format("%06d", wsResult));
    }
}
