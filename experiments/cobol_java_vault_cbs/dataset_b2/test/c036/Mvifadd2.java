public class Mvifadd2 {
    public static void main(String[] args) {
        int wsBase = 800;
        int wsBonus = 50;
        if (wsBase > 900) {
            wsBase = wsBase + wsBonus;
        }
        int wsResult = wsBase;
        System.out.println(String.format("%05d", wsResult));
    }
}
