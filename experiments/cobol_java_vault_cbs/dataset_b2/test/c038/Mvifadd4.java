public class Mvifadd4 {
    public static void main(String[] args) {
        int wsBase = 999;
        int wsBonus = 1;
        if (wsBase > 500) {
            wsBase = wsBase + wsBonus;
        }
        int wsResult = wsBase;
        System.out.println(String.format("%05d", wsResult));
    }
}
