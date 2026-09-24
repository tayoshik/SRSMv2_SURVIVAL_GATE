public class Nifcomp1 {
    public static void main(String[] args) {
        int wsA = 50;
        int wsB = 20;
        int wsC = 3;
        int wsResult;
        if (wsA > wsB) {
            wsResult = (wsA - wsB) * wsC;
        } else {
            wsResult = (wsB - wsA) + wsC;
        }
        System.out.println(String.format("%06d", wsResult));
    }
}
