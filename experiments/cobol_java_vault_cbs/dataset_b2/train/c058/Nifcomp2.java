public class Nifcomp2 {
    public static void main(String[] args) {
        int wsA = 10;
        int wsB = 40;
        int wsC = 2;
        int wsResult;
        if (wsA > wsB) {
            wsResult = (wsA - wsB) * wsC;
        } else {
            wsResult = (wsB - wsA) + wsC;
        }
        System.out.println(String.format("%06d", wsResult));
    }
}
