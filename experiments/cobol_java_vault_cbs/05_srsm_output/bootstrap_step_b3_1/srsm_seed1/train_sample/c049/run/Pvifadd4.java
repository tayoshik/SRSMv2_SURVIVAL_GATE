public class Pvifadd4 {
    public static void main(String[] args) {
  long wsI = 0L;
  long wsTotal = 0L;

  wsI = 1;
  while (!(wsI > 15)) {
      if (wsI > 5) {
          wsTotal = wsTotal + wsI;
      }
      wsI = wsI + 1;
  }
  System.out.println(String.format("%05d", wsTotal));
    }
}
