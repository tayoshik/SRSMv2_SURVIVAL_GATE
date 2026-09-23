public class Picxtest1 {
    public static void main(String[] args) {
        String wsFirst = "JOHN";
        String wsLast = "SMITH";
        String wsFull = String.format("%-11s", wsFirst + " " + wsLast);
        System.out.println(wsFull);
    }
}
