public class Mvifadd3 {
    public static void main(String[] args) {
        int wsBase = 200;
        int wsBonus = 400;
        if (wsBase > 100) {
            wsBase = wsBase + wsBonus;
        }
        int wsResult = wsBase;
        System.out.println(String.format("%05d", wsResult));
    }
}
