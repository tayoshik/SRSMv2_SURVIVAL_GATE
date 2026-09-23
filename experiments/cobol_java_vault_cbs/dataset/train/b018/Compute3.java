public class Compute3 {
    public static void main(String[] args) {
        int wsPrincipal = 1000;
        int wsRate = 5;
        int wsInterest = wsPrincipal * wsRate / 100;
        System.out.println(String.format("%05d", wsInterest));
    }
}
