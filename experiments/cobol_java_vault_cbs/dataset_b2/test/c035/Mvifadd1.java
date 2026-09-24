public class Mvifadd1 {
    public static void main(String[] args) {
        int wsBase = 500;
        int wsBonus = 100;
        if (wsBase > 300) {
            wsBase = wsBase + wsBonus;
        }
        int wsResult = wsBase;
        System.out.println(String.format("%05d", wsResult));
    }
}
