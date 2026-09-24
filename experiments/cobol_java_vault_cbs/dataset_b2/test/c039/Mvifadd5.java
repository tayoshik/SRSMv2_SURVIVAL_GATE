public class Mvifadd5 {
    public static void main(String[] args) {
        int wsBase = 300;
        int wsBonus = 200;
        if (wsBase > 250) {
            wsBase = wsBase + wsBonus;
        }
        int wsResult = wsBase;
        System.out.println(String.format("%05d", wsResult));
    }
}
