public class Longdep1 {
    public static void main(String[] args) {
        int wsA = 20;
        int wsB = 1;
        int wsA = 10;
        int wsB = 10;
        int wsB = 1;
        int wsResult;
        if (wsA > wsB) {
            wsResult = (wsA - ws